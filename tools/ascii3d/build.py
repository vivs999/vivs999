"""Build the animated ASCII SVGs for the profile README.

Run from the repository root:

    uv run --with numpy --with pillow python tools/ascii3d/build.py protein
    uv run --with numpy --with pillow python tools/ascii3d/build.py car --obj "path/to/nats assembly.obj"
"""

import argparse
from dataclasses import dataclass
from pathlib import Path

from geometry import KIND_AMBER, KIND_BASE, KIND_CYAN, KIND_RED, metalloprotein_spheres
from mesh import MeshScene, load_obj
from render import Scene, SphereScene, spin
from svg import DARK_THEME, LIGHT_THEME, frames_to_svg

CELL_ASPECT = 1.96
# The Fusion 360 bodies of the ball joint mount that holds the solar panel.
BALL_JOINT_MOUNT = frozenset(
    {"MeshBody1", "MeshBody1:1", "Body2", "Body4", "Body4:1", "Body5", "Body1:24", "Body1:25", "Body1:26"}
)


@dataclass(frozen=True)
class Target:
    out: Path
    title: str
    label: str
    legend: list[tuple[str, int]]
    pitch: float


PROTEIN = Target(
    out=Path("assets/metallothionein"),
    title="Metallothionein with seven zinc ions, turning (Boltz-1 prediction)",
    label="metallothionein  |  Boltz-1 model",
    legend=[("backbone", KIND_BASE), ("cysteine sulfur", KIND_AMBER), ("zinc, Zn-S bonds", KIND_CYAN)],
    pitch=0.35,
)
CAR = Target(
    out=Path("assets/solar-car"),
    title="2025 Senior Solar Sprint car from its Fusion 360 assembly, turning",
    label="solar sprint car  |  2025  |  Fusion 360",
    legend=[
        ("chassis", KIND_RED),
        ("solar panel", KIND_CYAN),
        ("ball joint mount", KIND_AMBER),
        ("other parts", KIND_BASE),
    ],
    pitch=0.45,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target", choices=["protein", "car"])
    parser.add_argument("--cif", type=Path, default=Path("assets/data/P62338_boltz1.cif"))
    parser.add_argument("--obj", type=Path)
    parser.add_argument("--frames", type=int, default=72)
    parser.add_argument("--seconds", type=float, default=7.2)
    parser.add_argument("--cols", type=int, default=70)
    parser.add_argument("--rows", type=int, default=36)
    parser.add_argument("--font-px", type=float, default=9.0)
    args = parser.parse_args()

    if args.target == "protein":
        target, scene = PROTEIN, SphereScene(metalloprotein_spheres(args.cif))
    else:
        if args.obj is None:
            parser.error("the car target needs --obj")
        target, scene = CAR, MeshScene(load_obj(args.obj, BALL_JOINT_MOUNT))
    build(target, scene, args)


def build(target: Target, scene: Scene, args: argparse.Namespace) -> None:
    """Render the scene and write one SVG for each theme."""
    frames = spin(scene, args.frames, args.cols, args.rows, target.pitch, CELL_ASPECT)
    for suffix, theme in (("light", LIGHT_THEME), ("dark", DARK_THEME)):
        path = target.out.with_name(f"{target.out.name}-{suffix}.svg")
        svg = frames_to_svg(
            frames[suffix], theme, args.seconds, args.font_px, target.title, target.label, target.legend
        )
        path.write_text(svg)
        print(f"wrote {path} ({path.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
