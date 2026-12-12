"""Write terminal windows as SVG: a title bar image and a body image.

The README puts the title bar in the <summary> of a <details> element and the
body in the <details>. A click on the title bar opens or closes the window.

A body is a list of lines. Each line is a list of spans. Each span has a text
and a role. The role sets the color and the weight. A command line is the
heading of the lines under it. A typed body shows its lines one at a time when
the image loads, and then shows a cursor that blinks.
"""

from dataclasses import dataclass
from xml.sax.saxutils import escape

FONT_STACK = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
CHAR_WIDTH_EM = 0.602
PAD = 16
BAR = 34
RADIUS = 10
LINE_HEIGHT_EM = 1.5
LINE_DELAY_S = 0.09

COLORS = {
    "text": "#e6edf3",
    "body": "#c9d1d9",
    "cmd": "#ffffff",
    "dim": "#7d8590",
    "prompt": "#3fb950",
    "key": "#d29922",
    "accent": "#39c5cf",
    "red": "#f47067",
}
BOLD_ROLES = frozenset({"cmd"})
PANEL = "#0d1117"
BORDER = "#30363d"
BAR_FILL = "#161b22"
BUTTONS = ("#ff5f57", "#febc2e", "#28c840")


@dataclass(frozen=True)
class Span:
    text: str
    role: str = "body"


Line = list[Span]


def prompt(command: str, path: str = "~") -> Line:
    """Return a full shell prompt line that runs `command` in `path`."""
    return [
        Span("vivaan@github", "prompt"),
        Span(":", "dim"),
        Span(path, "accent"),
        Span("$ ", "dim"),
        Span(command, "cmd"),
    ]


def command(text: str) -> Line:
    """Return a short prompt line that runs `text`. It is the heading of the lines under it."""
    return [Span("$ ", "prompt"), Span(text, "cmd")]


def _spans(line: Line) -> str:
    parts = []
    for s in line:
        weight = ' font-weight="700"' if s.role in BOLD_ROLES else ""
        parts.append(f'<tspan fill="{COLORS[s.role]}"{weight}>{escape(s.text)}</tspan>')
    return "".join(parts)


def _document(width: float, height: float, title: str, style: str, content: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.1f} {height:.1f}" role="img" aria-label="{escape(title)}" '
        f'xml:space="preserve"><title>{escape(title)}</title><style>{style}</style>{content}</svg>\n'
    )


def title_bar_svg(label: str, width: float, hint: str = "") -> str:
    """Return the title bar of a window: rounded top corners, three buttons, a label and a hint.

    The hint is at the right end, for example "click to open".
    """
    w, r = width - 1, RADIUS
    shape = f"M0.5 {BAR} V{r + 0.5} a{r} {r} 0 0 1 {r} -{r} H{w - r + 0.5} a{r} {r} 0 0 1 {r} {r} V{BAR} Z"
    buttons = "".join(
        f'<circle cx="{PAD + 6 + 18 * i}" cy="{BAR / 2}" r="6" fill="{c}"/>' for i, c in enumerate(BUTTONS)
    )
    style = (
        f"text{{font-family:{FONT_STACK};font-size:12px;white-space:pre}}"
        f".label{{fill:{COLORS['text']};text-anchor:middle}}.hint{{fill:{COLORS['dim']};text-anchor:end}}"
    )
    content = (
        f'<path d="{shape}" fill="{BAR_FILL}" stroke="{BORDER}"/>{buttons}'
        f'<text class="label" x="{width / 2:.1f}" y="{BAR / 2 + 4}">{escape(label)}</text>'
        f'<text class="hint" x="{width - PAD:.1f}" y="{BAR / 2 + 4}">{escape(hint)}</text>'
    )
    return _document(width, BAR, label, style, content)


def body_svg(lines: list[Line], width: float, title: str, font_px: float = 14.0, typed: bool = False) -> str:
    """Return the body of a window: square top corners, so that it joins the title bar above it.

    If `typed` is true, the lines appear one at a time and a cursor blinks
    after the last line.
    """
    line_px = font_px * LINE_HEIGHT_EM
    height = PAD + len(lines) * line_px + PAD
    w, h, r = width - 1, height - 1, RADIUS
    shape = f"M0.5 0 H{w + 0.5} V{h - r + 0.5} a{r} {r} 0 0 1 -{r} {r} H{r + 0.5} a{r} {r} 0 0 1 -{r} -{r} Z"
    rows = []
    for i, line in enumerate(lines):
        delay = f' style="animation-delay:{i * LINE_DELAY_S:.2f}s"' if typed else ""
        rows.append(f'<text class="l" x="{PAD}" y="{PAD + (i + 0.78) * line_px:.1f}"{delay}>{_spans(line)}</text>')
    style = f"text{{font-family:{FONT_STACK};font-size:{font_px}px;white-space:pre}}"
    cursor = ""
    if typed:
        x = PAD + sum(len(s.text) for s in lines[-1]) * font_px * CHAR_WIDTH_EM
        y = PAD + (len(lines) - 1) * line_px + (line_px - font_px * 1.2) / 2
        cursor = (
            f'<rect class="cursor" x="{x:.1f}" y="{y:.1f}" width="{font_px * 0.6:.1f}" height="{font_px * 1.2:.1f}" '
            f'fill="{COLORS["text"]}" style="animation-delay:{len(lines) * LINE_DELAY_S:.2f}s"/>'
        )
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
    content = f'<path d="{shape}" fill="{PANEL}" stroke="{BORDER}"/>' + "".join(rows) + cursor
    return _document(width, height, title, style, content)


def status_bar_svg(left: str, right: str, width: float, font_px: float = 11.0) -> str:
    """Return an SVG document for a one-line status bar, in the style of tmux."""
    height = 24
    style = f"text{{font-family:{FONT_STACK};font-size:{font_px}px;white-space:pre}}"
    content = (
        f'<rect x="0.5" y="0.5" width="{width - 1:.1f}" height="{height - 1}" rx="6" fill="{COLORS["prompt"]}"/>'
        f'<text x="10" y="16" fill="{PANEL}">{escape(left)}</text>'
        f'<text x="{width - 10:.1f}" y="16" fill="{PANEL}" text-anchor="end">{escape(right)}</text>'
    )
    return _document(width, height, left, style, content)
