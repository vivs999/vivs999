"""Write ASCII frames as an animated SVG.

The SVG uses CSS animation only. GitHub shows it in an <img> element, which
does not run scripts. Each frame is a group. A group is visible for one time
step in each cycle.
"""

from dataclasses import dataclass
from xml.sax.saxutils import escape

from render import Frame

CHAR_WIDTH_EM = 0.602
LINE_HEIGHT_EM = 1.18
FONT_STACK = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


PAD = 16
BAR = 30
FOOTER = 30


@dataclass(frozen=True)
class Theme:
    base: str
    amber: str
    cyan: str
    red: str
    panel: str
    border: str
    caption: str


LIGHT_THEME = Theme(
    base="#57606a", amber="#9a6700", cyan="#0969da", red="#cf222e", panel="#f6f8fa", border="#d0d7de", caption="#656d76"
)
DARK_THEME = Theme(
    base="#8b949e", amber="#d29922", cyan="#39c5cf", red="#f47067", panel="#0d1117", border="#30363d", caption="#7d8590"
)


def _row_text(chars: str, kinds: list[int], theme: Theme) -> str:
    """Return the SVG text content for one row, with one tspan for each run of a color."""
    colors = (theme.base, theme.amber, theme.cyan, theme.red)
    parts: list[str] = []
    start = 0
    for i in range(1, len(chars) + 1):
        if i == len(chars) or kinds[i] != kinds[start]:
            run = escape(chars[start:i])
            if kinds[start] == 0:
                parts.append(run)
            else:
                parts.append(f'<tspan fill="{colors[kinds[start]]}">{run}</tspan>')
            start = i
    return "".join(parts)


def _window(width: float, height: float, theme: Theme, label: str, legend: list[tuple[str, int]]) -> str:
    """Return the panel, the title bar, the label and the color legend of a terminal window.

    Each legend item is a text and a kind. The kind sets the color of the text.
    """
    dots = "".join(
        f'<circle cx="{PAD + 6 + 18 * i}" cy="{BAR / 2}" r="5.5" fill="{color}"/>'
        for i, color in enumerate(("#ff5f57", "#febc2e", "#28c840"))
    )
    return (
        f'<rect x="0.5" y="0.5" width="{width - 1:.1f}" height="{height - 1:.1f}" rx="10" '
        f'fill="{theme.panel}" stroke="{theme.border}"/>'
        f'<line x1="0" y1="{BAR}" x2="{width:.1f}" y2="{BAR}" stroke="{theme.border}"/>'
        f'{dots}<text class="label" x="{width / 2:.1f}" y="{BAR / 2 + 4}">{escape(label)}</text>'
        f'<line x1="0" y1="{height - FOOTER:.1f}" x2="{width:.1f}" y2="{height - FOOTER:.1f}" stroke="{theme.border}"/>'
        f'<text class="label" x="{width / 2:.1f}" y="{height - FOOTER / 2 + 4:.1f}">{_legend(legend, theme)}</text>'
    )


def _legend(items: list[tuple[str, int]], theme: Theme) -> str:
    """Return the legend items as colored tspans with a wide gap between them."""
    colors = (theme.base, theme.amber, theme.cyan, theme.red)
    return "    ".join(f'<tspan fill="{colors[kind]}">{escape(text)}</tspan>' for text, kind in items)


def frames_to_svg(
    frames: list[Frame],
    theme: Theme,
    seconds: float,
    font_px: float,
    title: str,
    label: str,
    legend: list[tuple[str, int]],
) -> str:
    """Return an SVG document that plays `frames` in a loop of `seconds`, in a terminal window."""
    cols = len(frames[0].chars[0])
    rows = len(frames[0].chars)
    art_w = cols * font_px * CHAR_WIDTH_EM
    line = font_px * LINE_HEIGHT_EM
    width = art_w + 2 * PAD
    height = BAR + PAD + rows * line + PAD + FOOTER
    step = seconds / len(frames)
    visible_pct = 100 / len(frames)

    groups = []
    for k, frame in enumerate(frames):
        lines = "".join(
            f'<text x="{width / 2:.1f}" y="{BAR + PAD + (r + 0.85) * line:.1f}" textLength="{art_w:.1f}" '
            f'lengthAdjust="spacing">{_row_text(text, frame.kinds[r], theme)}</text>'
            for r, text in enumerate(frame.chars)
        )
        groups.append(f'<g class="f f{k}" style="animation-delay:{k * step:.4f}s">{lines}</g>')

    style = (
        f"text{{font-family:{FONT_STACK};font-size:{font_px}px;white-space:pre;"
        f"text-anchor:middle;fill:{theme.base}}}"
        f".label{{font-size:11px;fill:{theme.caption}}}"
        f".f{{visibility:hidden;animation:spin {seconds}s steps(1,end) infinite}}"
        f"@keyframes spin{{0%{{visibility:visible}}{visible_pct:.4f}%{{visibility:hidden}}"
        f"100%{{visibility:hidden}}}}"
        "@media (prefers-reduced-motion:reduce){.f{animation:none}.f0{visibility:visible}}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.1f} {height:.1f}" role="img" aria-label="{escape(title)}" '
        f'xml:space="preserve"><title>{escape(title)}</title><style>{style}</style>'
        + _window(width, height, theme, label, legend)
        + "".join(groups)
        + "</svg>\n"
    )
