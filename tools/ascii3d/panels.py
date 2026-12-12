"""Build the terminal windows of the profile README, and the README itself.

Run from the repository root:

    uv run python tools/ascii3d/panels.py

Each window has a title bar image and a body image in assets/terminal/. The
README puts each window in a <details> element, so a click on the title bar
opens or closes it. The text of each window is in this file, and the alt
attribute of each image has the same text.
"""

import html
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

from terminal import Line, Span, body_svg, command, prompt, status_bar_svg, title_bar_svg

WIDTH = 800
WRAP = 88
OUT = Path("assets/terminal")
README = Path("README.md")
RENDER_WIDTH = 396

BANNER = r"""
 _    ___                            ____             __    __            _
| |  / (_)   ______ _____ _____     / __ \____  _____/ /_  / /___ _____  (_)
| | / / / | / / __ `/ __ `/ __ \   / /_/ / __ \/ ___/ __ \/ / __ `/ __ \/ /
| |/ / /| |/ / /_/ / /_/ / / / /  / _, _/ /_/ / /__/ / / / / /_/ / / / / /
|___/_/ |___/\__,_/\__,_/_/ /_/  /_/ |_|\____/\___/_/ /_/_/\__,_/_/ /_/_/
""".strip("\n").splitlines()

ABOUT = (
    "I write simulation and machine-learning code. I'm a computational physics research intern at Vanderbilt "
    "University, where I run time-dependent Hartree-Fock simulations of heavy-ion fusion and write the Fortran "
    "and C++ that reduces their output to fusion observables. In independent research I built a pipeline that "
    "predicts where a marine animal lives from the structure of a single protein. I also wrote the Monte Carlo "
    "model that set the gearing of my TSA team's solar sprint car, and I lead the parametric CAD in Fusion 360 "
    "for my VEX robotics team."
)


@dataclass(frozen=True)
class Section:
    command: str
    text: str


@dataclass(frozen=True)
class Window:
    name: str
    label: str
    sections: list[Section]
    link: str = ""
    is_open: bool = False
    hint: str = "click to open or close"
    lead: list[Line] = field(default_factory=list)


def wrapped(text: str) -> list[Line]:
    return [[Span(part)] for part in textwrap.wrap(text, WRAP)]


def body_lines(window: Window, full_prompt: bool) -> list[Line]:
    """Return the body lines: each section is a command line and the text under it."""
    lines: list[Line] = list(window.lead)
    for section in window.sections:
        lines.append(prompt(section.command) if full_prompt else command(section.command))
        lines.extend(wrapped(section.text))
        lines.append([])
    if full_prompt:
        lines.append(prompt(""))
    else:
        lines.pop()
    return lines


def alt_text(window: Window) -> str:
    return " ".join(f"{s.command}: {s.text}" for s in window.sections)


HEADER = Window(
    name="header",
    label="vivaan@github: ~ (zsh)",
    hint="",
    is_open=True,
    lead=[*([Span(row, "accent")] for row in BANNER), []],
    sections=[
        Section("whoami", "Vivaan Rochlani"),
        Section("cat about.txt", ABOUT),
        Section("cat languages.txt", "Python, Fortran, R, C++, Swift"),
        Section("cat tools.txt", "OpenMP, scikit-learn, ESM-2, Boltz-1, Fusion 360"),
        Section("ls projects", "marine-mt-structure    Senior-Solar-Sprint-Simulations    DS4Mouse"),
    ],
)

WINDOWS = [
    Window(
        name="renders",
        label="~/renders",
        link="https://github.com/vivs999/vivs999/tree/main/tools/ascii3d",
        sections=[
            Section(
                "cat left.txt",
                "Metallothionein from the Antarctic icefish Chionodraco rastrospinosus. This is the Boltz-1 "
                "zinc-bound model, one of the 532 predicted structures in marine-mt-structure.",
            ),
            Section("cat right.txt", "The 2025 solar sprint car, from its Fusion 360 assembly."),
            Section(
                "cat renderer.txt", "Both are drawn by tools/ascii3d in this repository, written in Python with numpy."
            ),
        ],
    ),
    Window(
        name="marine-mt-structure",
        label="~/projects/marine-mt-structure",
        link="https://github.com/vivs999/marine-mt-structure",
        sections=[
            Section(
                "cat summary.txt",
                "Predicts the habitat of 145 marine species from one protein, metallothionein, with a random "
                "forest on ESM-2 sequence embeddings and Boltz-1 zinc-site geometry.",
            ),
            Section(
                "cat results/habitat.txt",
                "0.870 accuracy (SD 0.011), in a cohort where the largest class holds 63% of records.",
            ),
            Section("cat results/temperature.txt", "Recovers sea surface temperature at r = 0.526 (SD 0.028)."),
            Section(
                "cat results/zinc-geometry.txt",
                "The predicted zinc geometry added nothing measurable over the sequence embeddings.",
            ),
            Section(
                "cat results/ancestry.txt",
                "A phylogenetic correction (PGLS, 139 species) cuts the habitat-temperature R^2 from 0.399 to "
                "0.095, so shared ancestry explains most of that relationship, though a smaller part stays "
                "significant.",
            ),
            Section("cat limits.txt", "The classifier itself is not corrected for ancestry."),
            Section("cat stack.txt", "Python, R, scikit-learn, ESM-2, Boltz-1"),
        ],
    ),
    Window(
        name="senior-solar-sprint-simulations",
        label="~/projects/Senior-Solar-Sprint-Simulations",
        link="https://github.com/vivs999/Senior-Solar-Sprint-Simulations",
        sections=[
            Section(
                "cat summary.txt",
                "A Monte Carlo simulation of a Pitsco Solar Sprint car in Fortran, parallelized with OpenMP. It "
                "models motor torque, drag and friction across thousands of car configurations.",
            ),
            Section(
                "cat results.txt",
                "It set the car's gearing and predicted the real car's performance within 10%.",
            ),
            Section(
                "cat nationals-2025.txt",
                "At the 2025 TSA National Leadership Conference the car ran 4th fastest in the preliminary runs, "
                "and the team reached the national semifinals (top 16).",
            ),
            Section("cat stack.txt", "Fortran, OpenMP"),
        ],
    ),
    Window(
        name="ds4mouse",
        label="~/projects/DS4Mouse",
        link="https://github.com/vivs999/DS4Mouse",
        sections=[
            Section(
                "cat summary.txt",
                "A native Mac menu bar app that turns a USB or Bluetooth DualShock 4 touchpad into a mouse.",
            ),
            Section("cat features.txt", "Remappable gestures and buttons, and a command-line interface."),
            Section("cat stack.txt", "Swift"),
        ],
    ),
]


def write_window(window: Window, full_prompt: bool, typed: bool) -> None:
    (OUT / f"{window.name}-bar.svg").write_text(title_bar_svg(window.label, WIDTH, window.hint))
    lines = body_lines(window, full_prompt)
    (OUT / f"{window.name}.svg").write_text(body_svg(lines, WIDTH, alt_text(window), typed=typed))


def window_html(window: Window) -> str:
    """Return the <details> block of one window.

    GitHub puts a link to the image file around a bare <img>, and a click on
    that link opens the file and does not open the window. An <img> in a
    <picture> does not get that link.
    """
    body = f'<img src="{OUT}/{window.name}.svg" width="{WIDTH}" alt="{html.escape(alt_text(window))}">'
    if window.link:
        body = f'<a href="{window.link}">{body}</a>'
    return (
        f"<details{' open' if window.is_open else ''}>\n"
        f'<summary><picture><img src="{OUT}/{window.name}-bar.svg" width="{WIDTH}" '
        f'alt="{html.escape(window.label)}"></picture></summary>\n'
        f"{body}\n</details>\n"
    )


def renders_html() -> str:
    """Return the row of the two animated renders."""
    items = (
        (
            "metallothionein",
            "ASCII rendering of a metallothionein protein turning in place, with its zinc ions in color",
        ),
        ("solar-car", "ASCII rendering of the 2025 solar sprint car turning in place, from its Fusion 360 assembly"),
    )
    images = "\n".join(
        f'  <picture><img src="assets/{name}-dark.svg" width="{RENDER_WIDTH}" alt="{html.escape(alt)}"></picture>'
        for name, alt in items
    )
    return f"<p>\n{images}\n</p>\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    write_window(HEADER, full_prompt=True, typed=True)
    for window in WINDOWS:
        write_window(window, full_prompt=False, typed=False)
    status = "[vivs999] 0:zsh* 1:renders 2:marine-mt-structure 3:solar-sprint 4:ds4mouse"
    (OUT / "status.svg").write_text(status_bar_svg(status, "github.com/vivs999", WIDTH))
    parts = [window_html(HEADER), renders_html(), *(window_html(w) for w in WINDOWS)]
    parts.append(f'<img src="{OUT}/status.svg" width="{WIDTH}" alt="">\n')
    README.write_text("\n".join(parts))
    print(f"wrote {README} and {len(WINDOWS) + 1} windows in {OUT}")


if __name__ == "__main__":
    main()
