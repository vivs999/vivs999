"""Build the macOS Terminal window of the profile README, and the README itself.

Run from the repository root:

    uv run python tools/ascii3d/panels.py

The window has one pane. Its body is a stack of segments: one for the about
text and one for each project. The segments join with no gap, so the body
looks like one pane, and each project segment is a link to its repository.
The text of each segment is in this file, and the alt attribute of each image
has the same text.
"""

import hashlib
import html
import textwrap
from dataclasses import dataclass
from pathlib import Path

from terminal import THEMES, Line, Span, body_svg, prompt, title_bar_svg

WIDTH = 820
WRAP = 90
ASSETS = Path("assets/terminal")
RENDER_WIDTH = 410
TITLE = "vivaan — ~ — zsh"

ABOUT = (
    "I write simulation and machine-learning code. I'm a computational physics research intern at Vanderbilt "
    "University, where I run time-dependent Hartree-Fock simulations of heavy-ion fusion and write the Fortran "
    "and C++ that reduces their output to fusion observables. In independent research I built a pipeline that "
    "predicts where a marine animal lives from the structure of a single protein. I also wrote the Monte Carlo "
    "model that set the gearing of my TSA team's solar sprint car, and I lead the parametric CAD in Fusion 360 "
    "for my VEX robotics team."
)


@dataclass(frozen=True)
class Segment:
    name: str
    folder: str
    sections: list[tuple[str, str]]
    enter: str = ""
    repo: str = ""


SEGMENTS = [
    Segment(
        name="about",
        folder="~",
        sections=[
            ("whoami", "Vivaan Rochlani"),
            ("cat about.txt", ABOUT),
            ("cat languages.txt", "Python, Fortran, R, C++, Swift"),
            ("cat tools.txt", "OpenMP, scikit-learn, ESM-2, Boltz-1, Fusion 360"),
            ("ls projects", "marine-mt-structure    solar-sprint-sims    DS4Mouse"),
        ],
    ),
    Segment(
        name="marine-mt-structure",
        folder="marine-mt-structure",
        enter="cd projects/marine-mt-structure",
        repo="https://github.com/vivs999/marine-mt-structure",
        sections=[
            (
                "cat summary.txt",
                (
                    "Predicts the habitat of 145 marine species from one protein, metallothionein, with a random forest "
                    "on ESM-2 sequence embeddings and Boltz-1 zinc-site geometry."
                ),
            ),
            (
                "cat results/habitat.txt",
                "0.870 accuracy (SD 0.011), in a cohort where the largest class holds 63% of records.",
            ),
            ("cat results/temperature.txt", "Recovers sea surface temperature at r = 0.526 (SD 0.028)."),
            (
                "cat results/zinc-geometry.txt",
                "The predicted zinc geometry added nothing measurable over the sequence embeddings.",
            ),
            (
                "cat results/ancestry.txt",
                (
                    "A phylogenetic correction (PGLS, 139 species) cuts the habitat-temperature R^2 from 0.399 to 0.095, "
                    "so shared ancestry explains most of that relationship, though a smaller part stays significant."
                ),
            ),
            ("cat limits.txt", "The classifier itself is not corrected for ancestry."),
            ("cat stack.txt", "Python, R, scikit-learn, ESM-2, Boltz-1"),
        ],
    ),
    Segment(
        name="solar-sprint",
        folder="solar-sprint-sims",
        enter="cd ../solar-sprint-sims",
        repo="https://github.com/vivs999/Senior-Solar-Sprint-Simulations",
        sections=[
            (
                "cat summary.txt",
                (
                    "A Monte Carlo simulation of a Pitsco Solar Sprint car in Fortran, parallelized with OpenMP. It models "
                    "motor torque, drag and friction across thousands of car configurations."
                ),
            ),
            ("cat results.txt", "It set the car's gearing and predicted the real car's performance within 10%."),
            (
                "cat nationals-2025.txt",
                (
                    "At the 2025 TSA National Leadership Conference the car ran 4th fastest in the preliminary runs, and "
                    "the team reached the national semifinals (top 16)."
                ),
            ),
            ("cat stack.txt", "Fortran, OpenMP"),
        ],
    ),
    Segment(
        name="ds4mouse",
        folder="DS4Mouse",
        enter="cd ../DS4Mouse",
        repo="https://github.com/vivs999/DS4Mouse",
        sections=[
            (
                "cat summary.txt",
                "A native Mac menu bar app that turns a USB or Bluetooth DualShock 4 touchpad into a mouse.",
            ),
            ("cat features.txt", "Remappable gestures and buttons, and a command-line interface."),
            ("cat stack.txt", "Swift"),
        ],
    ),
]


def segment_lines(segment: Segment, previous_folder: str, last: bool) -> list[Line]:
    """Return the lines of one segment.

    A project segment starts with the cd command into its folder, and each of
    its commands is the heading of the text under it.
    """
    lines: list[Line] = []
    if segment.enter:
        lines.append(prompt(segment.enter, previous_folder))
        lines.append([])
    for command, text in segment.sections:
        lines.append(prompt(command, segment.folder))
        lines.extend([Span(part)] for part in textwrap.wrap(text, WRAP))
        lines.append([])
    if segment.repo:
        lines.append([Span(f"repository: {segment.repo}", "accent")])
    if last:
        lines.extend([[], prompt("", segment.folder)])
    return lines


def alt_text(segment: Segment) -> str:
    text = " ".join(f"{command}: {body}" for command, body in segment.sections)
    return f"{text} Repository: {segment.repo}" if segment.repo else text


def write_assets() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for stale in ASSETS.glob("*.svg"):
        stale.unlink()
    for theme, palette in THEMES.items():
        (ASSETS / f"title-{theme}.svg").write_text(title_bar_svg(TITLE, WIDTH, palette))
        folder = "~"
        for i, segment in enumerate(SEGMENTS):
            last = i == len(SEGMENTS) - 1
            lines = segment_lines(segment, folder, last)
            svg = body_svg(lines, WIDTH, palette, alt_text(segment), bottom=last, cursor=last)
            (ASSETS / f"body-{segment.name}-{theme}.svg").write_text(svg)
            folder = segment.folder


def versioned(path: str) -> str:
    """Return the path with a short hash of the file as a query string.

    The GitHub image proxy keeps old images. A new hash gives a new URL when
    the file changes, so the proxy fetches the new file.
    """
    digest = hashlib.sha1(Path(path).read_bytes()).hexdigest()[:10]
    return f"{path}?v={digest}"


def picture(stem: str, width: int, alt: str) -> str:
    """Return a <picture> with a light and a dark source.

    GitHub puts a link to the image file around a bare <img>. An <img> in a
    <picture> does not get that link. The align="top" attribute removes the
    space under each image, so that the parts of the window touch.
    """
    dark, light = versioned(f"{stem}-dark.svg"), versioned(f"{stem}-light.svg")
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="{dark}">'
        f'<img src="{light}" width="{width}" align="top" alt="{html.escape(alt)}"></picture>'
    )


def window_html() -> str:
    rows = [picture(f"{ASSETS}/title", WIDTH, TITLE)]
    for segment in SEGMENTS:
        image = picture(f"{ASSETS}/body-{segment.name}", WIDTH, alt_text(segment))
        rows.append(f'<a href="{segment.repo}">{image}</a>' if segment.repo else image)
    return '<p align="center">\n' + "<br>\n".join(rows) + "\n</p>\n"


def renders_html() -> str:
    items = (
        (
            "metallothionein",
            "ASCII rendering of a metallothionein protein turning in place, with its zinc ions in color",
        ),
        ("solar-car", "ASCII rendering of the 2025 solar sprint car turning in place, from its Fusion 360 assembly"),
    )
    images = "".join(picture(f"assets/{name}", RENDER_WIDTH, alt) for name, alt in items)
    caption = (
        "Left: the Boltz-1 zinc-bound model of metallothionein from the Antarctic icefish <i>Chionodraco "
        "rastrospinosus</i>, one of the 532 predicted structures in marine-mt-structure. Right: the 2025 solar sprint "
        'car, from its Fusion 360 assembly. Both are drawn by <a href="https://github.com/vivs999/vivs999/tree/main/'
        'tools/ascii3d">a small ASCII renderer</a>.'
    )
    return f'<p align="center">\n{images}\n</p>\n\n<p align="center"><sub>{caption}</sub></p>\n'


def main() -> None:
    write_assets()
    Path("README.md").write_text(window_html() + "\n" + renders_html())
    print(f"wrote README.md: one window with {len(SEGMENTS)} segments")


if __name__ == "__main__":
    main()
