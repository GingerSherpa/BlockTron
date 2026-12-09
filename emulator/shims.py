"""Lightweight CircuitPython displayio/font shims for local screen prototyping.

These classes mirror the subset of ``displayio`` and ``adafruit_bitmap_font``
used by BlockTron firmware so developers can prototype and iterate on any
64x32 LED screen concept locally without hardware.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


def dim_color(color: int, level: int) -> int:
    """Match Source/code.py's integer RGB brightness scaling (1..10)."""
    level = max(1, min(int(level), 10))
    if level == 10:
        return int(color) & 0xFFFFFF
    fraction = level / 10.0
    channels = []
    for shift in (16, 8, 0):
        value = ((int(color) >> shift) & 0xFF) * fraction
        channels.append(max(int(value), 1) if value > 0 else 0)
    return (channels[0] << 16) | (channels[1] << 8) | channels[2]


class Bitmap:
    """Minimal displayio.Bitmap stand-in backed by a flat integer array."""

    def __init__(self, width: int = 64, height: int = 32, value_count: int = 256) -> None:
        self.width = int(width)
        self.height = int(height)
        self.value_count = int(value_count)
        self._data = [0] * (self.width * self.height)

    def fill(self, value: int) -> None:
        clamped = int(value)
        self._data = [clamped] * (self.width * self.height)

    def _index(self, position: tuple[int, int]) -> int:
        x, y = position
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError(f"Pixel {(x, y)} outside {self.width}x{self.height} bitmap")
        return y * self.width + x

    def __getitem__(self, position: tuple[int, int]) -> int:
        return self._data[self._index(position)]

    def __setitem__(self, position: tuple[int, int], value: int) -> None:
        self._data[self._index(position)] = int(value)


class Palette:
    """Minimal displayio.Palette stand-in with optional transparency."""

    def __init__(self, color_count: int) -> None:
        self._colors = [0] * int(color_count)
        self._transparent: set[int] = set()

    def __len__(self) -> int:
        return len(self._colors)

    def __getitem__(self, index: int) -> int:
        return self._colors[index]

    def __setitem__(self, index: int, value: int) -> None:
        self._colors[index] = int(value) & 0xFFFFFF

    def make_transparent(self, index: int) -> None:
        self._transparent.add(int(index))

    def make_opaque(self, index: int) -> None:
        self._transparent.discard(int(index))

    def is_transparent(self, index: int) -> bool:
        return int(index) in self._transparent


class TileGrid:
    """Minimal displayio.TileGrid pairing a Bitmap and Palette at (x, y)."""

    def __init__(
        self,
        bitmap: Bitmap,
        *,
        pixel_shader: Palette,
        x: int = 0,
        y: int = 0,
    ) -> None:
        self.bitmap = bitmap
        self.pixel_shader = pixel_shader
        self.x = int(x)
        self.y = int(y)
        self.hidden = False


class Group(list):
    """Minimal displayio.Group container for layered TileGrids and Groups."""

    def __init__(self, *, scale: int = 1, x: int = 0, y: int = 0) -> None:
        super().__init__()
        self.scale = max(1, int(scale))
        self.x = int(x)
        self.y = int(y)
        self.hidden = False


class _GlyphBitmap:
    def __init__(self, rows: list[str]) -> None:
        self._rows = rows

    def __getitem__(self, position: tuple[int, int]) -> bool:
        column, row = position
        return self._rows[row][column] == "1"


@dataclass(frozen=True)
class Glyph:
    width: int
    height: int
    dx: int
    dy: int
    shift_x: int
    bitmap: _GlyphBitmap


class BDFFont:
    """Wrap parsed BDF font JSON into CircuitPython's get_glyph() interface."""

    def __init__(self, parsed: dict[str, Any]) -> None:
        self.ascent = int(parsed.get("ascent", 0))
        self.descent = int(parsed.get("descent", 0))
        self._glyphs: dict[int, Glyph] = {}
        for key, raw in parsed.get("glyphs", {}).items():
            self._glyphs[int(key)] = Glyph(
                width=int(raw["width"]),
                height=int(raw["height"]),
                dx=int(raw["dx"]),
                dy=int(raw["dy"]),
                shift_x=int(raw["shiftX"]),
                bitmap=_GlyphBitmap(list(raw["rows"])),
            )

    def get_glyph(self, codepoint: int) -> Glyph | None:
        return self._glyphs.get(int(codepoint)) or self._glyphs.get(0)

    def load_glyphs(self, _glyphs: Any) -> None:
        """No-op compatibility shim for CircuitPython bitmap_font.load_glyphs."""


def measure_text(font: BDFFont, text: str, *, tight: bool = False) -> tuple[int, int]:
    """Measure pixel width and top offset of ``text`` rendered in ``font``."""
    width = 0
    cursor = 0
    top = 0
    for character in text:
        glyph = font.get_glyph(ord(character))
        if glyph is None:
            continue
        top = min(top, -glyph.height - glyph.dy)
        if tight:
            advance = 2 if character == " " else glyph.width + 1
            width = max(width, cursor + glyph.width)
        else:
            advance = max(glyph.shift_x, glyph.dx + glyph.width + 1)
            width = max(width, cursor + glyph.shift_x, cursor + glyph.dx + glyph.width)
        cursor += advance
    return width, top


def draw_text(
    bitmap: Bitmap,
    font: BDFFont,
    text: str,
    x: int,
    top: int,
    color_index: int,
    *,
    tight: bool = False,
) -> int:
    """Blit ``text`` onto ``bitmap`` with its top edge at ``top``. Returns width."""
    width, text_top = measure_text(font, text, tight=tight)
    cursor = int(x)
    for character in text:
        glyph = font.get_glyph(ord(character))
        if glyph is None:
            continue
        glyph_y = int(top) + (-glyph.height - glyph.dy - text_top)
        x_offset = 0 if tight else glyph.dx
        # 4x6-lean.bdf defines '+' as a tall 3x5 cross; trim its top/bottom rows
        # so '+' renders as a square 3x3 glyph matching firmware _draw_bitmap_text.
        trim_tall_plus = character == "+" and glyph.width == 3 and glyph.height == 5
        for row in range(glyph.height):
            if trim_tall_plus and (row == 0 or row == 4):
                continue
            for column in range(glyph.width):
                if glyph.bitmap[column, row]:
                    px = cursor + x_offset + column
                    py = glyph_y + row
                    if 0 <= px < bitmap.width and 0 <= py < bitmap.height:
                        bitmap[px, py] = color_index
        if tight:
            cursor += 2 if character == " " else glyph.width + 1
        else:
            cursor += max(glyph.shift_x, glyph.dx + glyph.width + 1)
    return width


def draw_rect(
    bitmap: Bitmap,
    x: int,
    y: int,
    width: int,
    height: int,
    color_index: int,
    *,
    filled: bool = False,
) -> None:
    """Draw a stroked or filled rectangle clamped to bitmap bounds."""
    for py in range(y, y + height):
        if not (0 <= py < bitmap.height):
            continue
        for px in range(x, x + width):
            if not (0 <= px < bitmap.width):
                continue
            if filled or py in (y, y + height - 1) or px in (x, x + width - 1):
                bitmap[px, py] = color_index


def draw_line(
    bitmap: Bitmap,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    color_index: int,
) -> None:
    """Draw a 1px Bresenham line clamped to bitmap bounds."""
    dx = abs(x1 - x0)
    sx = 1 if x0 < x1 else -1
    dy = -abs(y1 - y0)
    sy = 1 if y0 < y1 else -1
    error = dx + dy
    while True:
        if 0 <= x0 < bitmap.width and 0 <= y0 < bitmap.height:
            bitmap[x0, y0] = color_index
        if x0 == x1 and y0 == y1:
            break
        doubled = 2 * error
        if doubled >= dy:
            error += dy
            x0 += sx
        if doubled <= dx:
            error += dx
            y0 += sy


def draw_progress_bar(
    bitmap: Bitmap,
    x: int,
    y: int,
    width: int,
    height: int,
    progress: float,
    fill_color: int,
    track_color: int,
    *,
    show_ticks: bool = False,
) -> None:
    """Draw a bordered progress bar matching BlockTron's network stats bars."""
    clamped = max(0.0, min(float(progress), 1.0))
    draw_rect(bitmap, x, y, width, height, track_color, filled=False)
    inner_width = max(0, width - 2)
    filled = round(inner_width * clamped)
    if show_ticks and height >= 4:
        for quarter in (1, 2, 3):
            tick_x = x + 1 + (inner_width * quarter) // 4
            if tick_x > x + filled:
                bitmap[tick_x, y + 1] = track_color
                bitmap[tick_x, y + height - 2] = track_color
    if filled > 0 and height > 2:
        draw_rect(bitmap, x + 1, y + 1, filled, height - 2, fill_color, filled=True)


def flatten_to_rgb(
    root: Bitmap | TileGrid | Group,
    palette: Palette | None = None,
    *,
    width: int = 64,
    height: int = 32,
) -> list[int]:
    """Composite a Bitmap, TileGrid, or Group into a flat width*height RGB list."""
    frame = [0] * (width * height)

    def _blit_tilegrid(grid: TileGrid, offset_x: int, offset_y: int) -> None:
        if grid.hidden:
            return
        bmp = grid.bitmap
        pal = grid.pixel_shader
        base_x = offset_x + grid.x
        base_y = offset_y + grid.y
        for by in range(bmp.height):
            dy = base_y + by
            if not (0 <= dy < height):
                continue
            row_offset = dy * width
            for bx in range(bmp.width):
                dx = base_x + bx
                if not (0 <= dx < width):
                    continue
                index = bmp[bx, by]
                if pal.is_transparent(index):
                    continue
                if 0 <= index < len(pal):
                    frame[row_offset + dx] = pal[index]

    def _walk(node: Any, offset_x: int, offset_y: int) -> None:
        if isinstance(node, TileGrid):
            _blit_tilegrid(node, offset_x, offset_y)
        elif isinstance(node, Group):
            if node.hidden:
                return
            for child in node:
                _walk(child, offset_x + node.x, offset_y + node.y)

    if isinstance(root, Bitmap):
        if palette is None:
            raise ValueError("palette is required when flattening a bare Bitmap")
        _blit_tilegrid(TileGrid(root, pixel_shader=palette), 0, 0)
    else:
        _walk(root, 0, 0)

    return frame
