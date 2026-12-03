"""Example standalone screen concept for the BlockTron local emulator.

Copy this file inside ``emulator/screens/`` (or pass ``--screen path/to/file.py``)
to prototype any new 64x32 LED layout with hot reload before touching Source/code.py.
"""

from emulator.shims import draw_progress_bar, draw_text, measure_text

TITLE = "Concept Sandbox"
DESCRIPTION = "Starter 64x32 bitmap template — edit or duplicate in emulator/screens/"

PARAMS = [
    {
        "name": "header",
        "label": "Header",
        "type": "text",
        "default": "CONCEPT",
        "maxLength": 10,
    },
    {
        "name": "value",
        "label": "Primary value",
        "type": "text",
        "default": "21,000",
        "maxLength": 10,
    },
    {
        "name": "unit",
        "label": "Unit",
        "type": "text",
        "default": "SATS",
        "maxLength": 6,
    },
    {
        "name": "progress",
        "label": "Bar progress (%)",
        "type": "number",
        "default": 66,
        "min": 0,
        "max": 100,
        "step": 1,
    },
    {
        "name": "accent",
        "label": "Accent color",
        "type": "select",
        "default": "orange",
        "options": ["orange", "green", "cyan", "red"],
    },
    {
        "name": "show_ticks",
        "label": "Progress bar ticks",
        "type": "boolean",
        "default": False,
    },
]

PRESETS = {
    "Default": {
        "header": "CONCEPT",
        "value": "21,000",
        "unit": "SATS",
        "progress": 66,
        "accent": "orange",
        "show_ticks": False,
    },
    "Alert": {
        "header": "MEMPOOL",
        "value": "142",
        "unit": "SAT/VB",
        "progress": 94,
        "accent": "red",
        "show_ticks": False,
    },
    "Goal Hit": {
        "header": "ZAPS",
        "value": "100K",
        "unit": "SATS",
        "progress": 100,
        "accent": "green",
        "show_ticks": False,
    },
}

ACCENT_HEX = {
    "orange": 0xFF7A00,
    "green": 0x00E676,
    "cyan": 0x38B6FF,
    "red": 0xFF3030,
}


def render(bitmap, palette, fonts, params):
    """Draw a 64x32 concept card onto the provided Bitmap and Palette."""
    bitmap.fill(0)

    accent_hex = ACCENT_HEX.get(str(params.get("accent", "orange")), 0xFF7A00)
    palette[0] = 0x000000
    palette[1] = 0xFFFFFF
    palette[2] = accent_hex
    palette[3] = 0x38B6FF
    palette[4] = 0x666666

    small = fonts["/fonts/4x6-lean.bdf"]
    medium = fonts["/fonts/5x8-lean.bdf"]

    header = str(params.get("header", "CONCEPT")).upper()
    value = str(params.get("value", "21,000")).upper()
    unit = str(params.get("unit", "SATS")).upper()
    progress = max(0, min(100, float(params.get("progress", 66))))
    show_ticks = bool(params.get("show_ticks", False))

    draw_text(bitmap, small, header, 2, 1, 2, tight=True)
    pct_text = f"{progress:.0f}%"
    pct_w, _ = measure_text(small, pct_text, tight=True)
    draw_text(bitmap, small, pct_text, 62 - pct_w, 1, 1, tight=True)

    val_w, _ = measure_text(medium, value, tight=True)
    unit_w, _ = measure_text(small, unit, tight=True)
    gap = 3 if unit else 0
    start_x = max(1, (bitmap.width - (val_w + gap + unit_w)) // 2)
    draw_text(bitmap, medium, value, start_x, 9, 1, tight=True)
    if unit:
        draw_text(bitmap, small, unit, start_x + val_w + gap, 10, 3, tight=True)

    draw_progress_bar(
        bitmap,
        2,
        19,
        60,
        6,
        progress / 100.0,
        2,
        4,
        show_ticks=show_ticks,
    )

    footer = "DEV SANDBOX"
    footer_w, _ = measure_text(small, footer, tight=True)
    draw_text(bitmap, small, footer, (bitmap.width - footer_w) // 2, 26, 4, tight=True)
