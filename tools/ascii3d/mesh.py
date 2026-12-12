"""Render a CAD mesh from an OBJ file as a scene for the ASCII renderer.

The scene covers each triangle with points. Each frame turns the points and
puts each point into its sample. A depth test keeps the nearest point. The
points are made one time, so all frames use the same points and the image does
not flicker.
"""

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from geometry import KIND_AMBER, KIND_BASE, KIND_CYAN, KIND_RED, Spheres
from render import Grid, Samples, apply_fog, surface_shade

# Each rule is (word in the material name, color kind, transparent).
# The first rule that matches sets the kind. Other materials get KIND_BASE.
MATERIAL_RULES = (
    ("Glass", KIND_CYAN, True),
    ("(Red)", KIND_RED, False),
)
POINTS_PER_SAMPLE = 5.0
SEED = 20260906
# Fusion 360 writes OBJ files with +Z up. The renderer uses +Y up and +Z toward
# the viewer. This proper rotation maps (x, y, z) to (x, z, -y).
Z_UP_TO_Y_UP = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])


@dataclass(frozen=True)
class Mesh:
    vertices: np.ndarray
    faces: np.ndarray
    kinds: np.ndarray
    glass: np.ndarray


def load_obj(path: Path, highlight: frozenset[str] = frozenset()) -> Mesh:
    """Read the vertices, the triangles and the material of each triangle from an OBJ file.

    A polygon with more than three corners becomes a fan of triangles. A
    triangle in an OBJ group (a Fusion 360 body) whose name is in `highlight`
    gets KIND_AMBER.
    """
    vertices: list[list[float]] = []
    faces: list[list[int]] = []
    face_kind: list[int] = []
    face_glass: list[bool] = []
    kind, glass, group = KIND_BASE, False, ""
    for line in path.read_text().splitlines():
        if line.startswith("g "):
            group = line.split(maxsplit=1)[1]
        elif line.startswith("v "):
            vertices.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("usemtl "):
            name = line.split(maxsplit=1)[1]
            kind, glass = next(((k, g) for word, k, g in MATERIAL_RULES if word in name), (KIND_BASE, False))
        elif line.startswith("f "):
            corners = [int(token.split("/")[0]) for token in line.split()[1:]]
            corners = [c - 1 if c > 0 else len(vertices) + c for c in corners]
            for i in range(1, len(corners) - 1):
                faces.append([corners[0], corners[i], corners[i + 1]])
                face_kind.append(KIND_AMBER if group in highlight and not glass else kind)
                face_glass.append(glass)
    return Mesh(np.array(vertices), np.array(faces), np.array(face_kind), np.array(face_glass))


@dataclass(frozen=True)
class PointCloud:
    points: np.ndarray
    normals: np.ndarray
    kinds: np.ndarray
    glass: np.ndarray


def cover_with_points(mesh: Mesh, area_per_point: float) -> PointCloud:
    """Put random points on each triangle, with a mean of one point for each `area_per_point`.

    Each point keeps the unit normal and the kind of its triangle.
    """
    a, b, c = (mesh.vertices[mesh.faces[:, i]] for i in range(3))
    cross = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(cross, axis=1)
    normals = cross / np.maximum(2 * area[:, None], 1e-12)
    rng = np.random.default_rng(SEED)
    counts = np.floor(area / area_per_point + rng.random(len(area))).astype(int)
    tri = np.repeat(np.arange(len(area)), counts)
    u, v = rng.random(len(tri)), rng.random(len(tri))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    points = a[tri] + u[:, None] * (b[tri] - a[tri]) + v[:, None] * (c[tri] - a[tri])
    return PointCloud(points, normals[tri], mesh.kinds[tri], mesh.glass[tri])


def nearest_per_sample(key: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the samples that have points and the index of the nearest point in each."""
    order = np.lexsort((-z, key))
    samples, first = np.unique(key[order], return_index=True)
    return samples, order[first]


@dataclass
class MeshScene:
    """A scene made of a triangle mesh. Transparent triangles are kept apart."""

    mesh: Mesh
    bounds: Spheres = field(init=False)
    cloud: PointCloud | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        vertices = self.mesh.vertices @ Z_UP_TO_Y_UP.T
        vertices -= (vertices.min(axis=0) + vertices.max(axis=0)) / 2
        self.mesh = Mesh(vertices, self.mesh.faces, self.mesh.kinds, self.mesh.glass)
        self.bounds = Spheres(vertices, np.zeros(len(vertices)), np.zeros(len(vertices), dtype=int))

    def shade(self, rot: np.ndarray, grid: Grid) -> Samples:
        if self.cloud is None:
            self.cloud = cover_with_points(self.mesh, grid.step_x * grid.step_y / POINTS_PER_SAMPLE)
        cloud = self.cloud
        p = cloud.points @ rot.T
        n = cloud.normals @ rot.T
        n[n[:, 2] < 0] *= -1
        j = np.floor((p[:, 0] - grid.center_x) / grid.step_x + grid.width / 2).astype(int)
        i = np.floor(-(p[:, 1] - grid.center_y) / grid.step_y + grid.height / 2).astype(int)
        inside = (i >= 0) & (i < grid.height) & (j >= 0) & (j < grid.width)
        key = i * grid.width + j

        size = grid.height * grid.width
        depth = np.full(size, -np.inf)
        shade = np.zeros(size)
        kind = np.zeros(size, dtype=int)
        solid = np.flatnonzero(inside & ~cloud.glass)
        hit, near = nearest_per_sample(key[solid], p[solid, 2])
        pick = solid[near]
        depth[hit] = p[pick, 2]
        shade[hit] = surface_shade(n[pick, 0], n[pick, 1], n[pick, 2])
        kind[hit] = cloud.kinds[pick]

        glass_depth = np.full(size, -np.inf)
        clear = np.flatnonzero(inside & cloud.glass)
        if len(clear):
            hit, near = nearest_per_sample(key[clear], p[clear, 2])
            glass_depth[hit] = p[clear[near], 2]

        shape = (grid.height, grid.width)
        depth, shade, kind = depth.reshape(shape), shade.reshape(shape), kind.reshape(shape)
        apply_fog(shade, depth)
        return Samples(shade, depth, kind, glass_depth.reshape(shape))
