"""Draw the parts of a macOS Terminal window as SVG images.

A window has three rows: the title bar, the tab bar and the body. The README
shows each part as its own image, so that each tab can be a link. Each part
has a light and a dark version for the GitHub themes.

A body is a list of lines. Each line is a list of spans. Each span has a text
and a role. The role sets the color and the weight. A command line is the
heading of the lines under it.
"""

from dataclasses import dataclass
from xml.sax.saxutils import escape

FONT_STACK = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
UI_FONT_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
CHAR_WIDTH_EM = 0.602
PAD = 16
TITLE_H = 38
TAB_H = 34
RADIUS = 10
LINE_HEIGHT_EM = 1.5
LINE_DELAY_S = 0.08
BUTTONS = ("#ff5f57", "#febc2e", "#28c840")


@dataclass(frozen=True)
class Palette:
    chrome: str
    border: str
    title: str
    tab_text: str
    tab_active: str
    tab_active_text: str
    body: str
    text: str
    prompt: str
    command: str
    accent: str


LIGHT = Palette(
    chrome="#e9e9e9",
    border="#c9c9c9",
    title="#3a3a3a",
    tab_text="#6e6e6e",
    tab_active="#ffffff",
    tab_active_text="#1f1f1f",
    body="#ffffff",
    text="#1f2328",
    prompt="#6e7781",
    command="#000000",
    accent="#0969da",
)
DARK = Palette(
    chrome="#2b2b2b",
    border="#3d3d3d",
    title="#d0d0d0",
    tab_text="#9a9a9a",
    tab_active="#1e1e1e",
    tab_active_text="#f0f0f0",
    body="#1e1e1e",
    text="#d4d4d4",
    prompt="#8b949e",
    command="#ffffff",
    accent="#39c5cf",
)
THEMES = {"light": LIGHT, "dark": DARK}


@dataclass(frozen=True)
class Span:
    text: str
    role: str = "text"


Line = list[Span]


def prompt(command: str, folder: str = "~") -> Line:
    """Return a zsh prompt line in `folder` that runs `command`."""
    return [Span(f"vivaan@github {folder} % ", "prompt"), Span(command, "command")]


def _document(width: float, height: float, title: str, style: str, content: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.1f} {height:.1f}" role="img" aria-label="{escape(title)}" '
        f'xml:space="preserve"><title>{escape(title)}</title><style>{style}</style>{content}</svg>\n'
    )


def title_bar_svg(title: str, width: float, palette: Palette) -> str:
    """Return the title bar: rounded top corners, the three buttons and the window title."""
    w, r = width - 1, RADIUS
    shape = f"M0.5 {TITLE_H} V{r + 0.5} a{r} {r} 0 0 1 {r} -{r} H{w - r + 0.5} a{r} {r} 0 0 1 {r} {r} V{TITLE_H}"
    buttons = "".join(
        f'<circle cx="{20 + 20 * i}" cy="{TITLE_H / 2}" r="6.5" fill="{c}"/>' for i, c in enumerate(BUTTONS)
    )
    style = (
        f"text{{font-family:{UI_FONT_STACK};font-size:13px;font-weight:600;fill:{palette.title};text-anchor:middle}}"
    )
    content = (
        f'<path d="{shape} Z" fill="{palette.chrome}"/>'
        f'<path d="{shape}" fill="none" stroke="{palette.border}"/>{buttons}'
        f'<text x="{width / 2:.1f}" y="{TITLE_H / 2 + 4.5}">{escape(title)}</text>'
    )
    return _document(width, TITLE_H, title, style, content)


def tab_svg(label: str, width: float, active: bool, palette: Palette, first: bool, last: bool) -> str:
    """Return one tab of the tab bar. The active tab is a light pill with bold text."""
    style = (
        f"text{{font-family:{UI_FONT_STACK};font-size:12px;text-anchor:middle;"
        f"fill:{palette.tab_active_text if active else palette.tab_text};font-weight:{600 if active else 400}}}"
    )
    sides = f'<line x1="0.5" y1="0" x2="0.5" y2="{TAB_H}" stroke="{palette.border}"/>' if first else ""
    if last:
        sides += f'<line x1="{width - 0.5:.1f}" y1="0" x2="{width - 0.5:.1f}" y2="{TAB_H}" stroke="{palette.border}"/>'
    pill = (
        f'<rect x="4" y="4" width="{width - 8:.1f}" height="{TAB_H - 8}" rx="7" fill="{palette.tab_active}" '
        f'stroke="{palette.border}"/>'
        if active
        else f'<line x1="{width - 0.5:.1f}" y1="10" x2="{width - 0.5:.1f}" y2="{TAB_H - 10}" stroke="{palette.border}"/>'
    )
    content = (
        f'<rect x="0" y="0" width="{width:.1f}" height="{TAB_H}" fill="{palette.chrome}"/>{pill}{sides}'
        f'<text x="{width / 2:.1f}" y="{TAB_H / 2 + 4}">{escape(label)}</text>'
    )
    return _document(width, TAB_H, label, style, content)


def body_svg(
    lines: list[Line], width: float, palette: Palette, title: str, font_px: float = 14.0, typed: bool = False
) -> str:
    """Return the body: square top corners, so that it joins the tab bar above it.

    If `typed` is true, the lines appear one at a time and a cursor blinks
    after the last line. Each line stays visible if a viewer does not run CSS
    animation.
    """
    line_px = font_px * LINE_HEIGHT_EM
    height = PAD + len(lines) * line_px + PAD
    w, h, r = width - 1, height - 1, RADIUS
    shape = f"M0.5 0 V{h - r + 0.5} a{r} {r} 0 0 0 {r} {r} H{w - r + 0.5} a{r} {r} 0 0 0 {r} -{r} V0"
    colors = {"text": palette.text, "prompt": palette.prompt, "command": palette.command, "accent": palette.accent}
    rows = []
    for i, line in enumerate(lines):
        spans = "".join(
            f'<tspan fill="{colors[s.role]}"{' font-weight="700"' if s.role == "command" else ""}>'
            f"{escape(s.text)}</tspan>"
            for s in line
        )
        delay = f' style="animation-delay:{i * LINE_DELAY_S:.2f}s"' if typed else ""
        rows.append(f'<text class="l" x="{PAD}" y="{PAD + (i + 0.78) * line_px:.1f}"{delay}>{spans}</text>')
    style = f"text{{font-family:{FONT_STACK};font-size:{font_px}px;white-space:pre}}"
    cursor = ""
    if typed:
        x = PAD + sum(len(s.text) for s in lines[-1]) * font_px * CHAR_WIDTH_EM
        y = PAD + (len(lines) - 1) * line_px + (line_px - font_px * 1.2) / 2
        cursor = (
            f'<rect class="cursor" x="{x:.1f}" y="{y:.1f}" width="{font_px * 0.6:.1f}" height="{font_px * 1.2:.1f}" '
            f'fill="{palette.command}" style="animation-delay:{len(lines) * LINE_DELAY_S:.2f}s"/>'
        )
        style += (
            ".l{animation:show .01s linear backwards}"
            ".cursor{animation:blink 1.1s steps(1,end) infinite backwards}"
            "@keyframes show{from{opacity:0}to{opacity:1}}"
            "@keyframes blink{0%{opacity:1}50%{opacity:0}100%{opacity:0}}"
            "@media (prefers-reduced-motion:reduce){.l,.cursor{animation:none}}"
        )
    content = (
        f'<path d="{shape} Z" fill="{palette.body}"/><path d="{shape}" fill="none" stroke="{palette.border}"/>'
        + "".join(rows)
        + cursor
    )
    return _document(width, height, title, style, content)
