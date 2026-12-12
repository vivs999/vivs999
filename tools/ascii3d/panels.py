"""Build the terminal panes of the profile README.

Run from the repository root:

    uv run python tools/ascii3d/panels.py

Each pane is an SVG file in assets/terminal/. The text of each pane is in
this file. The README shows the panes as images, and each image has the same
text in its alt attribute.
"""

import textwrap
from pathlib import Path

from terminal import Line, Span, pair, pane_svg, prompt, status_bar_svg

WIDTH = 824
WRAP = 100
OUT = Path("assets/terminal")

BANNER = r"""
 _    ___                            ____             __    __            _
| |  / (_)   ______ _____ _____     / __ \____  _____/ /_  / /___ _____  (_)
| | / / / | / / __ `/ __ `/ __ \   / /_/ / __ \/ ___/ __ \/ / __ `/ __ \/ /
| |/ / /| |/ / /_/ / /_/ / / / /  / _, _/ /_/ / /__/ / / / / /_/ / / / / /
|___/_/ |___/\__,_/\__,_/_/ /_/  /_/ |_|\____/\___/_/ /_/_/\__,_/_/ /_/_/
""".strip("\n").splitlines()

ABOUT = (
    "I'm a computational physics research intern at Vanderbilt University, where I run time-dependent "
    "Hartree-Fock simulations of heavy-ion fusion and write the Fortran and C++ that reduces their output to "
    "fusion observables. In independent research I built a pipeline that predicts where a marine animal lives "
    "from the structure of a single protein. I also wrote the Monte Carlo model that set the gearing of my TSA "
    "team's solar sprint car, and I lead the parametric CAD in Fusion 360 for my VEX robotics team."
)


def text(value: str, role: str = "text") -> Line:
    return [Span(value, role)]


def wrapped(value: str, role: str = "text") -> list[Line]:
    return [text(part, role) for part in textwrap.wrap(value, WRAP)]


def header() -> list[Line]:
    return [
        *(text(row, "accent") for row in BANNER),
        [],
        prompt("whoami"),
        text("Vivaan Rochlani. I write simulation and machine-learning code."),
        [],
        prompt("cat about.txt"),
        *wrapped(ABOUT),
        [],
        prompt("cat stack.txt"),
        pair("languages", "Python  Fortran  R  C++  Swift"),
        pair("tools", "OpenMP  scikit-learn  ESM-2  Boltz-1  Fusion 360"),
        [],
        prompt("ls projects/"),
        text("marine-mt-structure/    Senior-Solar-Sprint-Simulations/    DS4Mouse/", "accent"),
        prompt(""),
    ]


def renders() -> list[Line]:
    return [
        pair("left", "metallothionein from the Antarctic icefish C. rastrospinosus: the Boltz-1 zinc-bound model,"),
        pair("", "one of the 532 predicted structures in marine-mt-structure"),
        pair("right", "the 2025 solar sprint car, from its Fusion 360 assembly"),
        pair("renderer", "tools/ascii3d in this repository, written in Python with numpy"),
    ]


def marine() -> list[Line]:
    return [
        text("Predicts the habitat of 145 marine species from one protein, metallothionein."),
        [],
        pair("habitat", "0.870 accuracy (SD 0.011); the largest class holds 63% of records"),
        pair("temperature", "sea surface temperature recovered at r = 0.526 (SD 0.028)"),
        pair("ancestry", "PGLS over 139 species cuts R^2 from 0.399 to 0.095: shared ancestry explains most"),
        pair("", "of the habitat-temperature relationship, and a smaller part stays significant"),
        pair("zinc geometry", "adds nothing measurable over ESM-2 sequence embeddings"),
        pair("limit", "the classifier itself is not corrected for ancestry", role="dim"),
        pair("stack", "Python  R  scikit-learn  ESM-2  Boltz-1", role="accent"),
    ]


def solar() -> list[Line]:
    return [
        text("A Monte Carlo simulation of a Pitsco Solar Sprint car in Fortran, parallelized with OpenMP."),
        [],
        pair("models", "motor torque, drag and friction across thousands of car configurations"),
        pair("result", "set the car's gearing and predicted the real car's performance within 10%"),
        pair("2025 TSA", "4th fastest in the preliminary runs at nationals; reached the semifinals (top 16)"),
        pair("stack", "Fortran  OpenMP", role="accent"),
    ]


def ds4mouse() -> list[Line]:
    return [
        text("A native Mac menu bar app that turns a USB or Bluetooth DualShock 4 touchpad into a mouse."),
        [],
        pair("features", "remappable gestures and buttons, and a command-line interface"),
        pair("stack", "Swift", role="accent"),
    ]


def plain(lines: list[Line]) -> str:
    """Return the text of the lines as one string, for the alt attribute.

    A line with no letter (for example, a line of the ASCII banner) is not
    part of the string.
    """
    words = (" ".join(s.text.strip() for s in line if s.text.strip()) for line in lines)
    return " ".join(w for w in words if any(ch.isalpha() for ch in w))


PANES = {
    "header": (header, "vivaan@github: ~ (zsh)", True),
    "renders": (renders, "~/renders", False),
    "marine-mt-structure": (marine, "~/projects/marine-mt-structure  |  click to open", False),
    "senior-solar-sprint-simulations": (solar, "~/projects/Senior-Solar-Sprint-Simulations  |  click to open", False),
    "ds4mouse": (ds4mouse, "~/projects/DS4Mouse  |  click to open", False),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (content, label, typed) in PANES.items():
        lines = content()
        svg = pane_svg(lines, label, WIDTH, dots=typed, typed=typed, title=plain(lines))
        (OUT / f"{name}.svg").write_text(svg)
        print(f"wrote {OUT / name}.svg  alt: {plain(lines)[:80]}...")
    status = status_bar_svg(
        "[vivs999] 0:about* 1:marine-mt-structure 2:solar-sprint 3:ds4mouse", "github.com/vivs999", WIDTH
    )
    (OUT / "status.svg").write_text(status)


if __name__ == "__main__":
    main()
