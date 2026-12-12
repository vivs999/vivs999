"""Render a 3D scene as ASCII frames that turn about the vertical axis.

A scene gives a sample grid of shade, depth and color kind for one view. This
module turns the grid into characters. The sphere scene is here. The mesh
scene is in mesh.py.
"""

from dataclasses import dataclass
from typing import Protocol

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
GLASS_KIND = 2


@dataclass(frozen=True)
class Frame:
    chars: list[str]
    kinds: list[list[int]]


@dataclass(frozen=True)
class Grid:
    """The sample grid of one frame and its place in model space."""

    cols: int
    rows: int
    scale: float
    center_x: float
    center_y: float
    cell_aspect: float

    @property
    def width(self) -> int:
        return self.cols * CELL_W

    @property
    def height(self) -> int:
        return self.rows * CELL_H

    @property
    def step_x(self) -> float:
        return self.scale / CELL_W

    @property
    def step_y(self) -> float:
        return self.scale * self.cell_aspect / CELL_H


@dataclass(frozen=True)
class Samples:
    """Shade, depth and kind for each sample. Depth is -inf where nothing is hit.

    `glass_depth` is the depth of the nearest transparent surface, or None if
    the scene has no transparent surface.
    """

    shade: np.ndarray
    depth: np.ndarray
    kind: np.ndarray
    glass_depth: np.ndarray | None = None


class Scene(Protocol):
    bounds: Spheres

    def shade(self, rot: np.ndarray, grid: Grid) -> Samples: ...


def rotation(yaw: float, pitch: float) -> np.ndarray:
    """Return the matrix that turns a model by `yaw` and then tilts it by `pitch`."""
    cy, sy = np.cos(yaw), np.sin(yaw)
    cp, sp = np.cos(pitch), np.sin(pitch)
    turn = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    tilt = np.array([[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]])
    return tilt @ turn


def fit_grid(bounds: Spheres, rotations: list[np.ndarray], cols: int, rows: int, cell_aspect: float) -> Grid:
    """Return the grid that keeps the model in view in all frames.

    The center is the middle of the box that holds the projected model in all
    frames. One center for all frames keeps the model steady while it turns.
    """
    lows, highs = [], []
    for rot in rotations:
        xy = (bounds.centers @ rot.T)[:, :2]
        lows.append((xy - bounds.radii[:, None]).min(axis=0))
        highs.append((xy + bounds.radii[:, None]).max(axis=0))
    low, high = np.min(lows, axis=0), np.max(highs, axis=0)
    span_x, span_y = high - low
    scale = max(span_x / (cols - 2), span_y / ((rows - 1) * cell_aspect))
    center = (low + high) / 2
    return Grid(cols, rows, float(scale), float(center[0]), float(center[1]), cell_aspect)


def surface_shade(nx: np.ndarray, ny: np.ndarray, nz: np.ndarray) -> np.ndarray:
    """Return the Lambert and specular shade for unit normals that face the viewer."""
    light = LIGHT / np.linalg.norm(LIGHT)
    eye = np.array([0.0, 0.0, 1.0])
    half = (light + eye) / np.linalg.norm(light + eye)
    diffuse = np.clip(nx * light[0] + ny * light[1] + nz * light[2], 0.0, 1.0)
    gloss = np.clip(nx * half[0] + ny * half[1] + nz * half[2], 0.0, 1.0) ** SHININESS
    return np.clip(AMBIENT + DIFFUSE * diffuse + SPECULAR * gloss, 0.0, 1.0)


def apply_fog(shade: np.ndarray, depth: np.ndarray) -> None:
    """Make far samples darker than near samples, in place."""
    covered = np.isfinite(depth)
    if covered.any():
        near, far = depth[covered].max(), depth[covered].min()
        shade[covered] *= (1 - FOG) + FOG * (depth[covered] - far) / max(near - far, 1e-6)


@dataclass(frozen=True)
class SphereScene:
    """A scene made of opaque spheres. Each ray finds its front sphere."""

    bounds: Spheres

    def shade(self, rot: np.ndarray, grid: Grid) -> Samples:
        xs = (np.arange(grid.width) + 0.5 - grid.width / 2) * grid.step_x + grid.center_x
        ys = -(np.arange(grid.height) + 0.5 - grid.height / 2) * grid.step_y + grid.center_y
        depth = np.full((grid.height, grid.width), -np.inf)
        shade = np.zeros((grid.height, grid.width))
        kind = np.zeros((grid.height, grid.width), dtype=int)
        model = self.bounds
        for (cx, cy, cz), r, k in zip(model.centers @ rot.T, model.radii, model.kinds, strict=True):
            j0 = max(int((cx - r - grid.center_x) / grid.step_x + grid.width / 2), 0)
            j1 = min(int((cx + r - grid.center_x) / grid.step_x + grid.width / 2) + 2, grid.width)
            i0 = max(int(-(cy + r - grid.center_y) / grid.step_y + grid.height / 2), 0)
            i1 = min(int(-(cy - r - grid.center_y) / grid.step_y + grid.height / 2) + 2, grid.height)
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
            value = surface_shade(dx / r * np.ones_like(d2), dy / r * np.ones_like(d2), dz / r)
            depth[window][front] = (cz + dz)[front]
            shade[window][front] = value[front]
            kind[window][front] = k
        apply_fog(shade, depth)
        return Samples(shade, depth, kind)


def to_frame(samples: Samples, edges: GlyphSet, invert: bool) -> Frame:
    """Convert the sample grid to characters and color kinds.

    A cell with little coverage is empty. A cell with part coverage is on the
    outline. It gets the edge character that has the nearest coverage shape.
    A cell with full coverage gets a ramp character from its mean shade.
    A transparent surface shows only its outline, in GLASS_KIND, where it is in
    front of the opaque surfaces. If `invert` is true, the frame is for dark ink
    on a light background. Then a dark surface gets a denser character.
    """
    covered = np.isfinite(samples.depth)
    rows, cols = covered.shape[0] // CELL_H, covered.shape[1] // CELL_W
    blocks = (rows, CELL_H, cols, CELL_W)
    coverage = covered.reshape(blocks).mean(axis=(1, 3))
    lit = np.where(covered, samples.shade, 0.0).reshape(blocks).sum(axis=(1, 3))
    mean_shade = lit / np.maximum(covered.reshape(blocks).sum(axis=(1, 3)), 1)
    full = coverage >= EDGE_BELOW
    if full.any():
        low, high = np.percentile(mean_shade[full], [STRETCH_LOW, STRETCH_HIGH])
        mean_shade = np.clip((mean_shade - low) / max(high - low, 1e-6), 0.0, 1.0)
    ink = LIGHT_THEME_FLOOR + (1 - LIGHT_THEME_FLOOR) * (1 - mean_shade) if invert else mean_shade
    ramp_index = np.clip((ink * (len(RAMP) - 1)).round().astype(int), 1, len(RAMP) - 1)
    edge_index = edges.match(grid_region_means(covered.astype(float), CELL_W, CELL_H), CONTRAST)
    cell_kind = np.where(covered, samples.kind, -1).reshape(blocks).max(axis=(1, 3)).clip(min=0)

    glass_edge = np.zeros((rows, cols), dtype=bool)
    glass_index = np.zeros((rows, cols), dtype=int)
    if samples.glass_depth is not None:
        glass = np.isfinite(samples.glass_depth)
        glass_coverage = glass.reshape(blocks).mean(axis=(1, 3))
        in_front = (glass & (samples.glass_depth > samples.depth)).reshape(blocks).mean(axis=(1, 3))
        glass_edge = (glass_coverage >= EMPTY_BELOW) & (glass_coverage < EDGE_BELOW) & (in_front >= EMPTY_BELOW)
        glass_index = edges.match(grid_region_means(glass.astype(float), CELL_W, CELL_H), CONTRAST)

    chars, kinds = [], []
    for r in range(rows):
        line, line_kinds = [], []
        for c in range(cols):
            k = int(cell_kind[r, c])
            if glass_edge[r, c] and edges.chars[glass_index[r, c]] != " ":
                ch, k = edges.chars[glass_index[r, c]], GLASS_KIND
            elif coverage[r, c] < EMPTY_BELOW:
                ch = " "
            elif coverage[r, c] < EDGE_BELOW:
                ch = edges.chars[edge_index[r, c]]
            else:
                ch = RAMP[ramp_index[r, c]]
            line.append(ch)
            line_kinds.append(k if ch != " " else 0)
        chars.append("".join(line))
        kinds.append(line_kinds)
    return Frame(chars, kinds)


def spin(scene: Scene, frames: int, cols: int, rows: int, pitch: float, cell_aspect: float) -> dict[str, list[Frame]]:
    """Render one full turn of the scene in `frames` equal steps, for both themes."""
    edges = GlyphSet.from_font(EDGE_CHARSET, CELL_W, CELL_H)
    rotations = [rotation(2 * np.pi * k / frames, pitch) for k in range(frames)]
    grid = fit_grid(scene.bounds, rotations, cols, rows, cell_aspect)
    out: dict[str, list[Frame]] = {"dark": [], "light": []}
    for rot in rotations:
        samples = scene.shade(rot, grid)
        out["dark"].append(to_frame(samples, edges, invert=False))
        out["light"].append(to_frame(samples, edges, invert=True))
    return out
