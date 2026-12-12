"""Select an ASCII character for each cell from the shape of the light in the cell.

This follows the method of Alex Harri ("ASCII characters are not pixels",
https://alexharri.com/blog/ascii-rendering). Each cell has six sample regions
in two columns and three rows. Each character also has six values: the ink
coverage of the character in the same six regions. The renderer selects the
character with the nearest six values. Thus edges get characters such as
"/", "\\", "|" and "_", and flat areas get characters by their density.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REGION_ROWS = 3
REGION_COLS = 2
GLYPH_SCALE = 4
FONT_PATH = Path("/System/Library/Fonts/Menlo.ttc")
# Edge characters for the outline of the model. Letters and digits read as
# text, not as shape, so the set has symbols only.
EDGE_CHARSET = " .,'`-_/\\|()<>^v"


@dataclass(frozen=True)
class GlyphSet:
    chars: str
    vectors: np.ndarray

    @classmethod
    def from_font(cls, charset: str, cell_w: int, cell_h: int, font_path: Path = FONT_PATH) -> "GlyphSet":
        """Measure the six region values of each character in `charset`."""
        width, height = cell_w * GLYPH_SCALE, cell_h * GLYPH_SCALE
        font = ImageFont.truetype(str(font_path), size=round(width / 0.602))
        ascent, descent = font.getmetrics()
        top = (height - (ascent + descent)) / 2
        vectors = []
        for ch in charset:
            image = Image.new("L", (width, height), 0)
            ImageDraw.Draw(image).text((0, top), ch, font=font, fill=255)
            vectors.append(region_means(np.asarray(image, dtype=float) / 255.0))
        stack = np.array(vectors)
        stack /= np.maximum(stack.max(axis=0, keepdims=True), 1e-9)
        return cls(charset, stack)

    def match(self, cells: np.ndarray, contrast: float) -> np.ndarray:
        """Return the index of the nearest character for each cell vector.

        `cells` has the shape (..., 6). The contrast step divides each vector
        by its largest value, raises it to the power `contrast`, and then
        multiplies it by the largest value again. This makes edges sharper.
        """
        peak = cells.max(axis=-1, keepdims=True)
        safe = np.maximum(peak, 1e-9)
        sharp = (cells / safe) ** contrast * peak
        flat = sharp.reshape(-1, sharp.shape[-1])
        distance = ((flat[:, None, :] - self.vectors[None, :, :]) ** 2).sum(axis=2)
        return distance.argmin(axis=1).reshape(cells.shape[:-1])


def region_means(cell: np.ndarray) -> np.ndarray:
    """Return the mean of each of the six regions of one cell image."""
    h, w = cell.shape
    rows = np.array_split(np.arange(h), REGION_ROWS)
    cols = np.array_split(np.arange(w), REGION_COLS)
    return np.array([cell[np.ix_(r, c)].mean() for r in rows for c in cols])


def grid_region_means(samples: np.ndarray, cell_w: int, cell_h: int) -> np.ndarray:
    """Return the six region means for each cell of a sample grid.

    `samples` has the shape (rows * cell_h, cols * cell_w). The result has the
    shape (rows, cols, 6).
    """
    rows, cols = samples.shape[0] // cell_h, samples.shape[1] // cell_w
    rh, cw = cell_h // REGION_ROWS, cell_w // REGION_COLS
    blocks = samples.reshape(rows, REGION_ROWS, rh, cols, REGION_COLS, cw).mean(axis=(2, 5))
    return blocks.transpose(0, 2, 1, 3).reshape(rows, cols, REGION_ROWS * REGION_COLS)
