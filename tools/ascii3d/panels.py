"""Build the macOS Terminal windows of the profile README.

Run from the repository root:

    uv run python tools/ascii3d/panels.py

The README has one window for each tab, one under the other. Each window
shows its own tab as active. A tab is a link to the anchor of its window on
the same page. GitHub does not run scripts in a README, so a tab cannot change
a window in place. The text of each tab is in this file, and the alt attribute
of each body image has the same text.
"""

import hashlib
import html
import textwrap
from dataclasses import dataclass
from pathlib import Path

from terminal import THEMES, Line, Span, body_svg, prompt, tab_svg, title_bar_svg

WIDTH = 820
PLUS_WIDTH = 48
WRAP = 90
ASSETS = Path("assets/terminal")
RENDER_WIDTH = 410

ABOUT = (
    "I write simulation and machine-learning code. I'm a computational physics research intern at Vanderbilt "
    "University, where I run time-dependent Hartree-Fock simulations of heavy-ion fusion and write the Fortran "
    "and C++ that reduces their output to fusion observables. In independent research I built a pipeline that "
    "predicts where a marine animal lives from the structure of a single protein. I also wrote the Monte Carlo "
    "model that set the gearing of my TSA team's solar sprint car, and I lead the parametric CAD in Fusion 360 "
    "for my VEX robotics team."
)


@dataclass(frozen=True)
class Tab:
    name: str
    label: str
    folder: str
    sections: list[tuple[str, str]]
    repo: str = ""

    @property
    def anchor(self) -> str:
        return f"tab-{self.name}"


TABS = [
    Tab(
        name="about",
        label="about",
        folder="~",
        sections=[
            ("whoami", "Vivaan Rochlani"),
            ("cat about.txt", ABOUT),
            ("cat languages.txt", "Python, Fortran, R, C++, Swift"),
            ("cat tools.txt", "OpenMP, scikit-learn, ESM-2, Boltz-1, Fusion 360"),
            ("ls projects", "marine-mt-structure    solar-sprint-sims    DS4Mouse"),
        ],
    ),
    Tab(
        name="marine-mt-structure",
        label="marine-mt-structure",
        folder="marine-mt-structure",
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
    Tab(
        name="solar-sprint",
        label="solar-sprint-sims",
        folder="solar-sprint-sims",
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
    Tab(
        name="ds4mouse",
        label="DS4Mouse",
        folder="DS4Mouse",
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


def body_lines(tab: Tab) -> list[Line]:
    """Return the body lines. Each section is a command line and the text under it."""
    lines: list[Line] = []
    for command, text in tab.sections:
        lines.append(prompt(command, tab.folder))
        lines.extend([Span(part)] for part in textwrap.wrap(text, WRAP))
        lines.append([])
    if tab.repo:
        lines.append(prompt(f"open {tab.repo}", tab.folder))
    else:
        lines.append([Span("Click a tab to jump to a project on this page.", "accent")])
        lines.append([])
        lines.append(prompt("", tab.folder))
    return lines


def alt_text(tab: Tab) -> str:
    return " ".join(f"{command}: {text}" for command, text in tab.sections)


def tab_width(index: int) -> int:
    base = (WIDTH - PLUS_WIDTH) // len(TABS)
    return base + (WIDTH - PLUS_WIDTH - base * len(TABS) if index == len(TABS) - 1 else 0)


def write_assets() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for theme, palette in THEMES.items():
        for i, tab in enumerate(TABS):
            for active in (True, False):
                state = "active" if active else "idle"
                svg = tab_svg(tab.label, tab_width(i), active, palette, first=i == 0, last=False)
                (ASSETS / f"tab-{tab.name}-{state}-{theme}.svg").write_text(svg)
            title = f"vivaan — {tab.folder} — zsh"
            (ASSETS / f"title-{tab.name}-{theme}.svg").write_text(title_bar_svg(title, WIDTH, palette))
            body = body_svg(body_lines(tab), WIDTH, palette, alt_text(tab), typed=tab.name == "about")
            (ASSETS / f"body-{tab.name}-{theme}.svg").write_text(body)
        plus = tab_svg("+", PLUS_WIDTH, False, palette, first=False, last=True)
        (ASSETS / f"tab-plus-{theme}.svg").write_text(plus)


def picture(prefix: str, stem: str, width: int, alt: str) -> str:
    """Return a <picture> with a light and a dark source.

    GitHub puts a link to the image file around a bare <img>. An <img> in a
    <picture> does not get that link. The align="top" attribute removes the
    space under each image, so that the rows of the window touch.
    """
    dark, light = versioned(f"{prefix}/{stem}-dark.svg"), versioned(f"{prefix}/{stem}-light.svg")
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="{dark}">'
        f'<img src="{light}" width="{width}" align="top" alt="{html.escape(alt)}"></picture>'
    )


def versioned(path: str) -> str:
    """Return the path with a short hash of the file as a query string.

    The GitHub image proxy keeps old images. A new hash gives a new URL when
    the file changes, so the proxy fetches the new file.
    """
    digest = hashlib.sha1(Path(path).read_bytes()).hexdigest()[:10]
    return f"{path}?v={digest}"


def window_html(active: Tab, prefix: str) -> str:
    """Return the anchor and the three rows of the window. The tabs have no space between them."""
    title = picture(prefix, f"title-{active.name}", WIDTH, f"vivaan — {active.folder} — zsh")
    tabs = "".join(
        f'<a href="#{tab.anchor}">'
        + picture(prefix, f"tab-{tab.name}-{'active' if tab is active else 'idle'}", tab_width(i), f"{tab.label} tab")
        + "</a>"
        for i, tab in enumerate(TABS)
    )
    tabs += picture(prefix, "tab-plus", PLUS_WIDTH, "")
    body = picture(prefix, f"body-{active.name}", WIDTH, alt_text(active))
    if active.repo:
        body = f'<a href="{active.repo}">{body}</a>'
    return f'<a name="{active.anchor}"></a>\n<p align="center">\n{title}<br>\n{tabs}<br>\n{body}\n</p>\n'


def renders_html(prefix: str) -> str:
    items = (
        (
            "metallothionein",
            "ASCII rendering of a metallothionein protein turning in place, with its zinc ions in color",
        ),
        ("solar-car", "ASCII rendering of the 2025 solar sprint car turning in place, from its Fusion 360 assembly"),
    )
    images = "".join(picture(prefix, name, RENDER_WIDTH, alt) for name, alt in items)
    caption = (
        "Left: the Boltz-1 zinc-bound model of metallothionein from the Antarctic icefish <i>Chionodraco "
        "rastrospinosus</i>, one of the 532 predicted structures in marine-mt-structure. Right: the 2025 solar sprint "
        'car, from its Fusion 360 assembly. Both are drawn by <a href="https://github.com/vivs999/vivs999/tree/main/'
        'tools/ascii3d">a small ASCII renderer</a>.'
    )
    return f'<p align="center">\n{images}\n</p>\n\n<p align="center"><sub>{caption}</sub></p>\n'


def main() -> None:
    write_assets()
    parts = []
    for tab in TABS:
        parts.append(window_html(tab, "assets/terminal"))
        if tab.name == "about":
            parts.append(renders_html("assets"))
    Path("README.md").write_text("\n".join(parts))
    print(f"wrote README.md with {len(TABS)} windows")


if __name__ == "__main__":
    main()
