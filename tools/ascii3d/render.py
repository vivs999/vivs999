"""Render a set of spheres as ASCII frames that turn about the vertical axis."""

from dataclasses import dataclass

import numpy as np

from geometry import Spheres
from glyphs import EDGE_CHARSET, GlyphSet, grid_region_means

LIGHT = np.array([-0.45, 0.55, 0.70])
AMBIENT = 0.06
DIFFUSE = 0.80
SPECULAR = 0.55
SHININESS = 18
FOG = 0.45
CELL_W = 6
CELL_H = 12
CONTRAST = 2.2
RAMP = " .:-=+*#%@"
LIGHT_THEME_FLOOR = 0.10
EMPTY_BELOW = 0.12
EDGE_BELOW = 0.80
STRETCH_LOW = 4
STRETCH_HIGH = 98


@dataclass(frozen=True)
class Frame:
    chars: list[str]
    kinds: list[list[int]]


def rotation(yaw: float, pitch: float) -> np.ndarray:
    """Return the matrix that turns a model by `yaw` and then tilts it by `pitch`."""
    cy, sy = np.cos(yaw), np.sin(yaw)
    cp, sp = np.cos(pitch), np.sin(pitch)
    turn = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    tilt = np.array([[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]])
    return tilt @ turn


def fit_view(
    model: Spheres, rotations: list[np.ndarray], cols: int, rows: int, cell_aspect: float
) -> tuple[float, float, float]:
    """Return the scale and the center that keep the model in the grid in all frames.

    The scale is in model units per column. The center is the middle of the
    box that holds the projected model in all frames. One center for all
    frames keeps the model steady while it turns.
    """
    lows, highs = [], []
    for rot in rotations:
        xy = (model.centers @ rot.T)[:, :2]
        lows.append((xy - model.radii[:, None]).min(axis=0))
        highs.append((xy + model.radii[:, None]).max(axis=0))
    low, high = np.min(lows, axis=0), np.max(highs, axis=0)
    span_x, span_y = high - low
    scale = max(span_x / (cols - 2), span_y / ((rows - 1) * cell_aspect))
    center = (low + high) / 2
    return scale, float(center[0]), float(center[1])


def shade_samples(
    model: Spheres,
    rot: np.ndarray,
    cols: int,
    rows: int,
    view: tuple[float, float, float],
    cell_aspect: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cast one ray for each sample and return the shade, the depth and the kind.

    The sample grid has CELL_W x CELL_H samples in each character cell. A
    sphere changes only the samples in its bounding box.
    """
    scale, center_x, center_y = view
    width, height = cols * CELL_W, rows * CELL_H
    step_x, step_y = scale / CELL_W, scale * cell_aspect / CELL_H
    xs = (np.arange(width) + 0.5 - width / 2) * step_x + center_x
    ys = -(np.arange(height) + 0.5 - height / 2) * step_y + center_y
    light = LIGHT / np.linalg.norm(LIGHT)
    eye = np.array([0.0, 0.0, 1.0])
    half = (light + eye) / np.linalg.norm(light + eye)

    depth = np.full((height, width), -np.inf)
    shade = np.zeros((height, width))
    kind = np.zeros((height, width), dtype=int)
    for (cx, cy, cz), r, k in zip(model.centers @ rot.T, model.radii, model.kinds, strict=True):
        j0 = max(int((cx - r - center_x) / step_x + width / 2), 0)
        j1 = min(int((cx + r - center_x) / step_x + width / 2) + 2, width)
        i0 = max(int(-(cy + r - center_y) / step_y + height / 2), 0)
        i1 = min(int(-(cy - r - center_y) / step_y + height / 2) + 2, height)
        if j0 >= j1 or i0 >= i1:
            continue
        dx = xs[None, j0:j1] - cx
        dy = ys[i0:i1, None] - cy
        d2 = dx * dx + dy * dy
        dz = np.sqrt(np.maximum(r * r - d2, 0.0))
        window = (slice(i0, i1), slice(j0, j1))
        front = (d2 < r * r) & (cz + dz > depth[window])
        if not front.any():
            continue
        nx, ny, nz = (dx / r) * np.ones_like(d2), (dy / r) * np.ones_like(d2), dz / r
        diffuse = np.clip(nx * light[0] + ny * light[1] + nz * light[2], 0.0, 1.0)
        gloss = np.clip(nx * half[0] + ny * half[1] + nz * half[2], 0.0, 1.0) ** SHININESS
        value = np.clip(AMBIENT + DIFFUSE * diffuse + SPECULAR * gloss, 0.0, 1.0)
        depth[window][front] = (cz + dz)[front]
        shade[window][front] = value[front]
        kind[window][front] = k

    covered = np.isfinite(depth)
    if covered.any():
        near, far = depth[covered].max(), depth[covered].min()
        shade[covered] *= (1 - FOG) + FOG * (depth[covered] - far) / max(near - far, 1e-6)
    return shade, depth, kind


def to_frame(shade: np.ndarray, depth: np.ndarray, kind: np.ndarray, edges: GlyphSet, invert: bool) -> Frame:
    """Convert the sample grid to characters and color kinds.

    A cell with little coverage is empty. A cell with part coverage is on the
    outline. It gets the edge character that has the nearest coverage shape.
    A cell with full coverage gets a ramp character from its mean shade.
    If `invert` is true, the frame is for dark ink on a light background. Then
    a dark surface gets a denser character than a bright surface.
    """
    covered = np.isfinite(depth)
    rows, cols = covered.shape[0] // CELL_H, covered.shape[1] // CELL_W
    blocks = (rows, CELL_H, cols, CELL_W)
    coverage = covered.reshape(blocks).mean(axis=(1, 3))
    lit = np.where(covered, shade, 0.0).reshape(blocks).sum(axis=(1, 3))
    mean_shade = lit / np.maximum(covered.reshape(blocks).sum(axis=(1, 3)), 1)
    full = coverage >= EDGE_BELOW
    if full.any():
        low, high = np.percentile(mean_shade[full], [STRETCH_LOW, STRETCH_HIGH])
        mean_shade = np.clip((mean_shade - low) / max(high - low, 1e-6), 0.0, 1.0)
    ink = LIGHT_THEME_FLOOR + (1 - LIGHT_THEME_FLOOR) * (1 - mean_shade) if invert else mean_shade
    ramp_index = np.clip((ink * (len(RAMP) - 1)).round().astype(int), 1, len(RAMP) - 1)
    edge_index = edges.match(grid_region_means(covered.astype(float), CELL_W, CELL_H), CONTRAST)
    cell_kind = np.where(covered, kind, -1).reshape(blocks).max(axis=(1, 3)).clip(min=0)

    chars, kinds = [], []
    for r in range(rows):
        line, line_kinds = [], []
        for c in range(cols):
            if coverage[r, c] < EMPTY_BELOW:
                ch = " "
            elif coverage[r, c] < EDGE_BELOW:
                ch = edges.chars[edge_index[r, c]]
            else:
                ch = RAMP[ramp_index[r, c]]
            line.append(ch)
            line_kinds.append(int(cell_kind[r, c]) if ch != " " else 0)
        chars.append("".join(line))
        kinds.append(line_kinds)
    return Frame(chars, kinds)


def spin(model: Spheres, frames: int, cols: int, rows: int, pitch: float, cell_aspect: float) -> dict[str, list[Frame]]:
    """Render one full turn of the model in `frames` equal steps, for both themes."""
    edges = GlyphSet.from_font(EDGE_CHARSET, CELL_W, CELL_H)
    rotations = [rotation(2 * np.pi * k / frames, pitch) for k in range(frames)]
    view = fit_view(model, rotations, cols, rows, cell_aspect)
    out: dict[str, list[Frame]] = {"dark": [], "light": []}
    for rot in rotations:
        samples = shade_samples(model, rot, cols, rows, view, cell_aspect)
        out["dark"].append(to_frame(*samples, edges, invert=False))
        out["light"].append(to_frame(*samples, edges, invert=True))
    return out
