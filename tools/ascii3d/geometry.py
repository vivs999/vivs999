"""Load 3D models as sets of spheres for the ASCII renderer.

A model is a set of spheres. Each sphere has a center, a radius and a kind.
The kind sets the color of the sphere in the output.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

# Color kinds. svg.py maps each kind to a color of the theme.
KIND_BASE = 0
KIND_AMBER = 1
KIND_CYAN = 2
KIND_RED = 3

BACKBONE_RADIUS = 1.5
SIDE_CHAIN_RADIUS = 0.55
SULFUR_RADIUS = 1.7
ZINC_RADIUS = 2.4
BOND_RADIUS = 0.5
# The Zn-S contact rule of the marine-mt-structure project
# (src/extract_metalbound_features.py): a bond is a Zn to cysteine SG distance
# from 1.8 to 2.8 angstrom.
ZN_S_BOND_MIN = 1.8
ZN_S_BOND_MAX = 2.8
SAMPLE_STEP = 0.35


@dataclass(frozen=True)
class Spheres:
    centers: np.ndarray
    radii: np.ndarray
    kinds: np.ndarray

    def centered(self) -> "Spheres":
        """Return a copy with the centroid at the origin."""
        return Spheres(self.centers - self.centers.mean(axis=0), self.radii, self.kinds)


@dataclass(frozen=True)
class Atom:
    element: str
    name: str
    residue: str
    seq: int
    xyz: np.ndarray


def read_mmcif_atoms(path: Path) -> list[Atom]:
    """Read the ATOM and HETATM rows of an mmCIF file."""
    columns: list[str] = []
    atoms: list[Atom] = []
    for line in path.read_text().splitlines():
        if line.startswith("_atom_site."):
            columns.append(line.split(".", 1)[1].strip())
            continue
        if not columns or not line.startswith(("ATOM", "HETATM")):
            continue
        row = dict(zip(columns, line.split(), strict=False))
        seq = row["label_seq_id"]
        atoms.append(
            Atom(
                element=row["type_symbol"].upper(),
                name=row["label_atom_id"],
                residue=row["label_comp_id"],
                seq=int(seq) if seq.isdigit() else -1,
                xyz=np.array([float(row["Cartn_x"]), float(row["Cartn_y"]), float(row["Cartn_z"])]),
            )
        )
    return atoms


def catmull_rom(points: np.ndarray, step: float) -> np.ndarray:
    """Return points on a smooth curve through the given points.

    The distance between two output points is about `step`.
    """
    padded = np.vstack([points[0], points, points[-1]])
    out = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1 : i + 3]
        count = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0.0, 1.0, count, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(
                0.5
                * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            )
    out.append(points[-1])
    return np.array(out)


def segment(a: np.ndarray, b: np.ndarray, step: float) -> np.ndarray:
    """Return points on the straight line from `a` to `b`."""
    count = max(2, int(np.linalg.norm(b - a) / step) + 1)
    return np.linspace(a, b, count)


def metalloprotein_spheres(path: Path) -> Spheres:
    """Make a model of a metal-bound protein from an mmCIF file.

    All positions are the atom coordinates in the file. The model shows these
    items:

    - the backbone as a smooth tube through the CA atoms
    - each cysteine side chain as a thin rod from CA through CB to SG
    - each cysteine SG atom as a sphere
    - each zinc ion as a large sphere
    - each Zn-S bond that obeys the project rule (ZN_S_BOND_MIN, ZN_S_BOND_MAX)
      as a thin rod

    The radii are a drawing style and are not van der Waals radii.
    """
    atoms = read_mmcif_atoms(path)
    ca = np.array([a.xyz for a in atoms if a.name == "CA"])
    sulfurs = [a for a in atoms if a.residue == "CYS" and a.name == "SG"]
    zincs = [a for a in atoms if a.element == "ZN"]
    by_key = {(a.seq, a.name): a.xyz for a in atoms}

    parts: list[tuple[np.ndarray, float, int]] = [(catmull_rom(ca, SAMPLE_STEP), BACKBONE_RADIUS, KIND_BASE)]
    for s in sulfurs:
        cb = by_key[(s.seq, "CB")]
        parts.append((segment(by_key[(s.seq, "CA")], cb, SAMPLE_STEP), SIDE_CHAIN_RADIUS, KIND_BASE))
        parts.append((segment(cb, s.xyz, SAMPLE_STEP), SIDE_CHAIN_RADIUS, KIND_BASE))
        parts.append((s.xyz[None, :], SULFUR_RADIUS, KIND_AMBER))
    for z in zincs:
        parts.append((z.xyz[None, :], ZINC_RADIUS, KIND_CYAN))
        for s in sulfurs:
            if ZN_S_BOND_MIN <= np.linalg.norm(z.xyz - s.xyz) <= ZN_S_BOND_MAX:
                parts.append((segment(z.xyz, s.xyz, SAMPLE_STEP), BOND_RADIUS, KIND_CYAN))

    centers = np.vstack([p for p, _, _ in parts])
    radii = np.concatenate([np.full(len(p), r) for p, r, _ in parts])
    kinds = np.concatenate([np.full(len(p), k) for p, _, k in parts])
    return Spheres(centers, radii, kinds).centered()
