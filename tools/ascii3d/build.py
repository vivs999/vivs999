"""Build the animated ASCII SVGs for the profile README.

Run from the repository root:

    uv run --with numpy python tools/ascii3d/build.py
"""

import argparse
from pathlib import Path

from geometry import KIND_BASE, KIND_SULFUR, KIND_ZINC, metalloprotein_spheres
from render import spin
from svg import DARK_THEME, LIGHT_THEME, frames_to_svg

CELL_ASPECT = 1.96


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cif", type=Path, default=Path("assets/data/P62338_boltz1.cif"))
    parser.add_argument("--out", type=Path, default=Path("assets/metallothionein"))
    parser.add_argument("--frames", type=int, default=72)
    parser.add_argument("--seconds", type=float, default=7.2)
    parser.add_argument("--cols", type=int, default=96)
    parser.add_argument("--rows", type=int, default=44)
    parser.add_argument("--pitch", type=float, default=0.35)
    parser.add_argument("--font-px", type=float, default=9.0)
    args = parser.parse_args()

    model = metalloprotein_spheres(args.cif)
    frames = spin(model, args.frames, args.cols, args.rows, args.pitch, CELL_ASPECT)
    title = "Metallothionein with seven zinc ions, turning (Boltz-1 prediction)"
    label = "metallothionein  |  C. rastrospinosus  |  Boltz-1 model"
    legend = [("protein backbone", KIND_BASE), ("cysteine sulfur", KIND_SULFUR), ("zinc and Zn-S bonds", KIND_ZINC)]
    for suffix, theme in (("light", LIGHT_THEME), ("dark", DARK_THEME)):
        path = args.out.with_name(f"{args.out.name}-{suffix}.svg")
        path.write_text(frames_to_svg(frames[suffix], theme, args.seconds, args.font_px, title, label, legend))
        print(f"wrote {path} ({path.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
