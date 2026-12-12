"""Write text panes that look like a dark terminal, as static or typed SVG.

A pane is a list of lines. Each line is a list of spans. Each span has a text
and a role. The role sets the color. A typed pane shows its lines one at a
time when the image loads, and then shows a cursor that blinks.
"""

from dataclasses import dataclass
from xml.sax.saxutils import escape

FONT_STACK = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
PAD = 16
BAR = 30
LINE_HEIGHT_EM = 1.45
LINE_DELAY_S = 0.11

COLORS = {
    "text": "#e6edf3",
    "dim": "#7d8590",
    "prompt": "#3fb950",
    "key": "#d29922",
    "accent": "#39c5cf",
    "red": "#f47067",
}
PANEL = "#0d1117"
BORDER = "#30363d"
BAR_FILL = "#161b22"


@dataclass(frozen=True)
class Span:
    text: str
    role: str = "text"


Line = list[Span]


def prompt(command: str) -> Line:
    """Return a shell prompt line that runs `command`."""
    return [Span("vivaan@github", "prompt"), Span(":", "dim"), Span("~", "accent"), Span("$ ", "dim"), Span(command)]


def pair(key: str, value: str, width: int = 16, role: str = "text") -> Line:
    """Return a line with a key in a fixed-width column and a value after it."""
    return [Span(key.ljust(width), "key"), Span(value, role)]


def _spans(line: Line) -> str:
    return "".join(f'<tspan fill="{COLORS[s.role]}">{escape(s.text)}</tspan>' for s in line)


def pane_svg(
    lines: list[Line],
    label: str,
    width: float,
    font_px: float = 12.0,
    dots: bool = False,
    typed: bool = False,
    title: str = "",
) -> str:
    """Return an SVG document for one terminal pane.

    `label` goes in the title bar. If `dots` is true, the title bar has the
    three window buttons. If `typed` is true, the lines appear one at a time
    and a cursor blinks after the last line.
    """
    line_px = font_px * LINE_HEIGHT_EM
    height = BAR + PAD + len(lines) * line_px + PAD
    buttons = (
        "".join(
            f'<circle cx="{PAD + 6 + 18 * i}" cy="{BAR / 2}" r="5.5" fill="{color}"/>'
            for i, color in enumerate(("#ff5f57", "#febc2e", "#28c840"))
        )
        if dots
        else ""
    )
    rows = []
    for i, line in enumerate(lines):
        style = f' style="animation-delay:{i * LINE_DELAY_S:.2f}s"' if typed else ""
        y = BAR + PAD + (i + 0.8) * line_px
        rows.append(f'<text class="l" x="{PAD}" y="{y:.1f}"{style}>{_spans(line)}</text>')
    cursor = ""
    if typed:
        last = BAR + PAD + (len(lines) - 0.2) * line_px
        offset = PAD + sum(len(s.text) for s in lines[-1]) * font_px * 0.602
        cursor = (
            f'<rect class="cursor" x="{offset:.1f}" y="{last - font_px:.1f}" width="{font_px * 0.6:.1f}" '
            f'height="{font_px * 1.2:.1f}" fill="{COLORS["text"]}" '
            f'style="animation-delay:{len(lines) * LINE_DELAY_S:.2f}s"/>'
        )
    style = (
        f"text{{font-family:{FONT_STACK};font-size:{font_px}px;white-space:pre}}"
        f".label{{font-size:11px;fill:{COLORS['dim']};text-anchor:middle}}"
    )
    if typed:
        style += (
            # The base style shows each line. The "backwards" fill hides a line
            # only until its delay ends. If a viewer does not run CSS animation,
            # all lines stay visible.
            ".l{animation:show .01s linear backwards}"
            ".cursor{animation:blink 1.1s steps(1,end) infinite backwards}"
            "@keyframes show{from{opacity:0}to{opacity:1}}"
            "@keyframes blink{0%{opacity:1}50%{opacity:0}100%{opacity:0}}"
            "@media (prefers-reduced-motion:reduce){.l,.cursor{animation:none}}"
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.1f} {height:.1f}" role="img" aria-label="{escape(title or label)}" '
        f'xml:space="preserve"><title>{escape(title or label)}</title><style>{style}</style>'
        f'<rect x="0.5" y="0.5" width="{width - 1:.1f}" height="{height - 1:.1f}" rx="10" fill="{PANEL}" '
        f'stroke="{BORDER}"/>'
        f'<path d="M0.5 {BAR} V10.5 a10 10 0 0 1 10 -10 H{width - 10.5:.1f} a10 10 0 0 1 10 10 V{BAR} Z" '
        f'fill="{BAR_FILL}" stroke="{BORDER}"/>'
        f'{buttons}<text class="label" x="{width / 2:.1f}" y="{BAR / 2 + 4}">{escape(label)}</text>'
        + "".join(rows)
        + cursor
        + "</svg>\n"
    )


def status_bar_svg(left: str, right: str, width: float, font_px: float = 11.0) -> str:
    """Return an SVG document for a one-line status bar, in the style of tmux."""
    height = 24
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height}" '
        f'viewBox="0 0 {width:.1f} {height}" role="img" aria-label="{escape(left)}">'
        f"<style>text{{font-family:{FONT_STACK};font-size:{font_px}px;white-space:pre}}</style>"
        f'<rect x="0.5" y="0.5" width="{width - 1:.1f}" height="{height - 1}" rx="6" fill="{COLORS["prompt"]}"/>'
        f'<text x="10" y="16" fill="{PANEL}">{escape(left)}</text>'
        f'<text x="{width - 10:.1f}" y="16" fill="{PANEL}" text-anchor="end">{escape(right)}</text>'
        "</svg>\n"
    )
