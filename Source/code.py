# ------------------------- BlockTron.io Version 2.3.1  ------------------------
import time
import board
import gc
import os
import microcontroller
import adafruit_ntp
import json
import socketpool
import wifi
import rtc
import errno
import math
import displayio
from array import array
from adafruit_bitmap_font import bitmap_font
from adafruit_matrixportal.matrixportal import MatrixPortal
import storage

# ------------------------- Global Dim Level -----------------------------------
GLOBAL_DIM_LEVEL = 10  # change this from 1..10 as you like

def dim_color(color: int, level: int) -> int:

    # Clamp level into 1..10
    level = max(1, min(level, 10))
    # Convert to a 0.0–1.0 fraction
    frac = level / 10.0

    # Fast‐path for full on/off
    if frac <= 0.0:
        return 0
    if frac >= 1.0:
        return color

    # Scale each channel
    r0 = ((color >> 16) & 0xFF) * frac
    g0 = ((color >>  8) & 0xFF) * frac
    b0 = ( color        & 0xFF) * frac

    # Ensure non-zero channels stay at least 1
    r = max(int(r0), 1) if r0 > 0 else 0
    g = max(int(g0), 1) if g0 > 0 else 0
    b = max(int(b0), 1) if b0 > 0 else 0

    return (r << 16) | (g << 8) | b

# ----------------- Constants & Local Device Configuration ----------------------
DEVICE_KEYS_FILE = "/device_keys.json"

FREE_MEMORY_THRESHOLD = 90.0  # Below % free memory threshold, run garbage collection
GC_CHECK_INTERVAL = 300  # Garbage collection check interval in seconds
DEVICE_LOGGING_ENABLED = True  # Serial USB Console Printing enabled

# Text indices, hard-coded to regions of the screen
PRICE_TEXT_INDEX = 0
BLOCKHEIGHT_TEXT_INDEX = 1
MOSCOW_TEXT_INDEX = 2
STATUS_PIXEL_INDEX = 3
TICKER_TEXT_INDEX = 4
TIME_TEXT_INDEX = 5

# Colors
PRICE_COLOR = 0xFF4500
BLOCKHEIGHT_COLOR = 0x00FFFF
MOSCOW_COLOR = 0xFFFFFF
STATUS_PIXEL_COLOR = 0x00FF00
TICKER_COLOR = 0x6A0DAD
TIME_COLOR = 0x6A0DAD

# ------------------------- Fear & Greed Gauge ---------------------------------
# Set FEAR_GREED_ENABLED = True to rotate a Fear & Greed index gauge
# (alternative.me) onto the display alongside the dashboard.
FEAR_GREED_ENABLED = True
FEAR_GREED_PHOTO_MODE = False
FEAR_GREED_SHOW_EVERY = 180  # Seconds from one gauge appearance to the next
FEAR_GREED_SHOW_FOR = 20  # Seconds the gauge stays on screen each time
FEAR_GREED_REFRESH_INTERVAL = 3600  # Index updates daily; hourly is plenty
FEAR_GREED_API_URL = "https://api.alternative.me/fng/?limit=1"
FEAR_GREED_FONT = "/fonts/4x6-lean.bdf"
# (upper bound of band, label, LED color) for each classification band
FEAR_GREED_ZONES = (
    (24, "EXTREME FEAR", 0xFF1A1A),
    (49, "FEAR", 0xFFA000),
    (74, "GREED", 0x7DFF6A),
    (100, "EXTREME GREED", 0x00C43A),
)
FEAR_GREED_IDLE_DIM_LEVEL = 3  # Brightness (1..10) of the inactive bands
PRICE_CHART_BUCKET_COUNT = 48
PRICE_CHART_BUCKET_SECONDS = 1800
PRICE_CHART_LINE_COLOR = 0xFF4500
PRICE_CHART_UP_COLOR = 0x00FF66
PRICE_CHART_DOWN_COLOR = 0xFF3030
PRICE_CHART_LOADING_COLOR_INDEX = 8
PRICE_CHART_LOADING_TEXT = "LOADING 24H"
PRICE_CHART_LOADING_TOP = 26
PRICE_CHART_PHOTO_MODE = False
PRICE_CHART_PHOTO_PRICES = (
    53663, 53690, 53742, 53715, 53808, 53853, 53811, 53764,
    53802, 53890, 53966, 53928, 54010, 54058, 53977, 53910,
    53948, 53855, 53792, 53820, 53733, 53788, 53862, 53926,
    53901, 53982, 54070, 54022, 54108, 54153, 54084, 54013,
    53976, 54036, 54120, 54194, 54157, 54246, 54312, 54270,
    54338, 54295, 54211, 54172, 54225, 54188, 54236, 54200,
)
# ------------------------- Global Variables -----------------------------------

api_failure_count = 0  # Track failure counts for market data API
ticker_failure_count = 0  # Track failure counts for ticker API

last_data_fetch = time.monotonic()
last_ticker_update = time.monotonic()
last_gc_check = time.monotonic()
last_settings_fetch = time.monotonic()
last_time_update = time.monotonic()
last_ota_check = time.monotonic()
current_time_display = "0000"  # Initialize with a default value

last_displayed_btc_price = None
last_displayed_block_height = None
last_displayed_moscow_time = None
ticker_message = None
fear_greed_value = None
last_fear_greed_fetch = None
fear_greed_visible = False
display_mode = "dashboard"
display_mode_started = time.monotonic()
price_chart_open = array("I", [0] * PRICE_CHART_BUCKET_COUNT)
price_chart_high = array("I", [0] * PRICE_CHART_BUCKET_COUNT)
price_chart_low = array("I", [0] * PRICE_CHART_BUCKET_COUNT)
price_chart_close = array("I", [0] * PRICE_CHART_BUCKET_COUNT)
price_chart_start = 0
price_chart_count = 0
price_chart_bucket_started = None
price_chart_revision = 0
price_chart_render_key = None
price_chart_backfill_attempted = False
chart_visible = False

api_current_base_url = "https://api.blocktron.io/api:2Pxae5kP/live_data_new"
api_current_ticker_url = "https://api.blocktron.io/api:2Pxae5kP/live_data_ticker_new"
api_current_settings_url = "https://api.blocktron.io/api:2Pxae5kP/device/get_settings/"
# Optional 24h price history backfill endpoint (can also be set via cloud settings)
api_chart_history_url = ""

# Initialize device_id and api_key with default or empty values
device_id = "UNKNOWN_DEVICE"
device_api_key = "UNKNOWN_KEY"

# Default configuration values
conf_device_timezone_utc_offset = -5
conf_api_btc_price_refresh_interval = 30
conf_api_ticker_refresh_interval = 120
api_settings_refresh_interval = 180
device_max_failures_before_reboot = 3
conf_display_ticker_speed = 0.03
conf_device_boot_text_top = ""
conf_device_boot_text_bottom = "BlockTron"
conf_display_enable_moscow_time = True
conf_display_ticker_enabled = True
conf_status_pixel_enabled = True
conf_display_enable_clock = True
conf_display_update_pixel_duration = 0.01
device_button_check_interval = 0.1
conf_display_chart_enabled = True
conf_display_chart_style = "line"
conf_display_chart_fill_enabled = False
conf_display_chart_duration = 40

# ------------------------- Hardware Setup -------------------------------------

# Create MatrixPortal object for handling display and network connection
matrixportal = MatrixPortal(
    status_neopixel=board.NEOPIXEL,
    bit_depth=4,
    width=64,
    height=32,
    color_order="RGB",
    debug=False,
)

# -------------- NTP Sync With Timed Print and Local Time Functions --------------------
def sync_time(retries=3, delay=1):
    """Attempt to set RTC from NTP. On failure, fall back gracefully."""
    pool = socketpool.SocketPool(wifi.radio)
    ntp = adafruit_ntp.NTP(pool, server="pool.ntp.org", port=123)
    for attempt in range(1, retries + 1):
        try:
            rtc.RTC().datetime = ntp.datetime
            timed_print("Time synced via NTP on attempt", attempt)
            return True
        except OSError as e:
            timed_print(f"NTP sync attempt {attempt} failed:", e)
            time.sleep(delay)
    timed_print("All NTP sync attempts failed; continuing without accurate time")
    return False

def get_local_time_struct():
    utc_now = time.localtime()
    # Convert struct_time to "seconds since epoch"
    utc_seconds = time.mktime(utc_now)
    # Apply UTC offset (in hours)
    local_seconds = utc_seconds + (conf_device_timezone_utc_offset * 3600)
    return time.localtime(local_seconds)

def timed_print(*args, **kwargs):
    if not DEVICE_LOGGING_ENABLED:
        return
    local_struct = get_local_time_struct()
    time_str = "{:04d}/{:02d}/{:02d} {:02d}:{:02d}:{:02d}".format(
        local_struct.tm_year,
        local_struct.tm_mon,
        local_struct.tm_mday,
        local_struct.tm_hour,
        local_struct.tm_min,
        local_struct.tm_sec,
    )
    message = " ".join(str(a) for a in args)
    print(f"[{time_str}] {message}", **kwargs)

sync_time()

# ------------------------- Import Cloud Settings -----------------------------------
def load_device_keys():
    global device_id, device_api_key, settings_url
    try:
        with open(DEVICE_KEYS_FILE, "r") as f:
            data = json.load(f)
            device_id = data.get("deviceId", device_id)
            device_api_key = data.get("apiKey", device_api_key)
            timed_print(f"Loaded device_id: {device_id}")
            timed_print(f"Loaded device_api_key: {device_api_key}")
    except Exception as e:
        timed_print(f"Error loading device keys: {e}")
    settings_url = f"{api_current_settings_url}{device_id}"


def fetch_cloud_settings():
    global api_failure_count
    global conf_device_timezone_utc_offset
    global conf_api_btc_price_refresh_interval
    global conf_api_ticker_refresh_interval
    global api_settings_refresh_interval
    global device_max_failures_before_reboot
    global conf_display_ticker_speed
    global conf_device_boot_text_top
    global conf_device_boot_text_bottom
    global conf_display_enable_moscow_time
    global conf_display_ticker_enabled
    global conf_status_pixel_enabled
    global conf_display_enable_clock
    global conf_display_update_pixel_duration
    global device_button_check_interval
    global conf_display_chart_enabled
    global conf_display_chart_style
    global conf_display_chart_fill_enabled
    global conf_display_chart_duration
    global api_chart_history_url

    try:
        timed_print(f"Fetching settings from {settings_url}...")
        response = matrixportal.network.fetch(settings_url)
        if response.status_code == 200:
            settings_json = response.json()
            timed_print("Settings fetched successfully from cloud.")

            # Map JSON data to local variables with defaults if keys are missing
            conf_device_timezone_utc_offset = settings_json.get(
                "conf_device_timezone_utc_offset", conf_device_timezone_utc_offset
            )
            conf_api_btc_price_refresh_interval = settings_json.get(
                "conf_api_btc_price_refresh_interval",
                conf_api_btc_price_refresh_interval,
            )
            conf_api_ticker_refresh_interval = settings_json.get(
                "conf_api_ticker_refresh_interval", conf_api_ticker_refresh_interval
            )
            api_settings_refresh_interval = settings_json.get(
                "api_settings_refresh_interval", api_settings_refresh_interval
            )
            device_max_failures_before_reboot = settings_json.get(
                "device_max_failures_before_reboot", device_max_failures_before_reboot
            )
            conf_display_ticker_speed = settings_json.get(
                "conf_display_ticker_speed", conf_display_ticker_speed
            )
            conf_device_boot_text_top = str(
                settings_json.get(
                    "conf_device_boot_text_top", conf_device_boot_text_top
                )
            )
            conf_device_boot_text_bottom = str(
                settings_json.get(
                    "conf_device_boot_text_bottom", conf_device_boot_text_bottom
                )
            )
            conf_display_enable_moscow_time = settings_json.get(
                "conf_display_enable_moscow_time", conf_display_enable_moscow_time
            )
            conf_display_ticker_enabled = settings_json.get(
                "conf_display_ticker_enabled", conf_display_ticker_enabled
            )
            conf_display_enable_clock = settings_json.get(
                "conf_display_enable_clock", conf_display_enable_clock
            )
            conf_status_pixel_enabled = settings_json.get(
                "conf_status_pixel_enabled", conf_status_pixel_enabled
            )
            conf_display_update_pixel_duration = settings_json.get(
                "conf_display_update_pixel_duration", conf_display_update_pixel_duration
            )
            device_button_check_interval = settings_json.get(
                "device_button_check_interval", device_button_check_interval
            )
            conf_display_chart_enabled = settings_json.get(
                "conf_display_chart_enabled", conf_display_chart_enabled
            )
            chart_style = str(
                settings_json.get("conf_display_chart_style", conf_display_chart_style)
            ).lower()
            if chart_style in ("line", "candles"):
                conf_display_chart_style = chart_style
            chart_fill_enabled = settings_json.get(
                "conf_display_chart_fill_enabled", conf_display_chart_fill_enabled
            )
            if isinstance(chart_fill_enabled, bool):
                conf_display_chart_fill_enabled = chart_fill_enabled
            conf_display_chart_duration = settings_json.get(
                "conf_display_chart_duration", conf_display_chart_duration
            )
            chart_history_url = settings_json.get(
                "api_chart_history_url", api_chart_history_url
            )
            if isinstance(chart_history_url, str):
                api_chart_history_url = chart_history_url.strip()

            timed_print("Cloud settings have been updated.")
        else:
            timed_print(
                f"Failed to fetch settings. Status code: {response.status_code}"
            )
    except Exception as e:
        timed_print(f"Error fetching cloud settings: {e}")
        api_failure_count += 1
        if api_failure_count >= device_max_failures_before_reboot:
            timed_print("Exceeded API errors while fetching settings, rebooting...")
            microcontroller.reset()
    finally:
        try:
            response.close()
        except NameError:
            pass


# Load device keys and fetch initial cloud settings
load_device_keys()
fetch_cloud_settings()

# ------------------------- Display Setup --------------------------------------
matrixportal.add_text(
    text_position=(2, -6),
    text_color=dim_color(PRICE_COLOR, GLOBAL_DIM_LEVEL),
    text_scale=1,
    is_data=True,
    text_font="/fonts/Arial-Bold-12.bdf",
    text=conf_device_boot_text_top,
)

matrixportal.add_text(
    text_position=(2, 25),
    text_color=dim_color(BLOCKHEIGHT_COLOR, GLOBAL_DIM_LEVEL),
    text_scale=1,
    is_data=True,
    text_font="/fonts/5x8-lean.bdf",
    text=conf_device_boot_text_bottom,
)

matrixportal.add_text(
    text_position=(43, 25),
    text_color=dim_color(MOSCOW_COLOR, GLOBAL_DIM_LEVEL),
    text_scale=1,
    is_data=True,
    text_font="/fonts/5x8-lean.bdf",
    text="",
)

matrixportal.add_text(
    text_position=(60, -2),
    text_color=dim_color(STATUS_PIXEL_COLOR, GLOBAL_DIM_LEVEL),
    text_scale=1,
    is_data=True,
    text_font="/fonts/4x6-lean.bdf",
    text="",
)

matrixportal.add_text(
    text_position=(0, 18),
    text_color=dim_color(TICKER_COLOR, GLOBAL_DIM_LEVEL),
    text_scale=1,
    is_data=True,
    scrolling=True,
    text_font="/fonts/5x8-lean.bdf",
)

matrixportal.add_text(
    text_position=(43, 17),
    text_color=dim_color(TIME_COLOR, GLOBAL_DIM_LEVEL),
    text_scale=1,
    is_data=True,
    text_font="/fonts/5x8-lean.bdf",
    text="",
)

# ------------------------- Fear & Greed Gauge Setup ---------------------------
# Gauge geometry, in panel pixels (matches the emulator preview).
GAUGE_CENTER_X = 32
GAUGE_CENTER_Y = 23
GAUGE_OUTER_RADIUS = 22.6
GAUGE_INNER_RADIUS = 16.4
GAUGE_NEEDLE_LENGTH = 14
GAUGE_TEXT_TOP = 26
GAUGE_HUB = (
    (31, 21), (32, 21),
    (30, 22), (31, 22), (32, 22), (33, 22),
    (31, 23), (32, 23),
)
# Palette: 0 black, 1-4 arc bands, 5 white needle/number, 6 active label color
GAUGE_WHITE_INDEX = 5
GAUGE_LABEL_INDEX = 6

fear_greed_bitmap = None
fear_greed_palette = None
fear_greed_grid = None
fear_greed_font = None


def _gauge_angle(value):
    return math.pi * (1 - value / 100)


def _fear_greed_zone_index(value):
    for index, zone in enumerate(FEAR_GREED_ZONES):
        if value <= zone[0]:
            return index
    return len(FEAR_GREED_ZONES) - 1


def _build_fear_greed_arc():
    """Draw the four static arc bands once; brightness is set via the palette."""
    boundaries = [_gauge_angle(edge) for edge in (25, 50, 75)]
    arc = {}
    for y in range(GAUGE_CENTER_Y):
        for x in range(64):
            dx = x + 0.5 - GAUGE_CENTER_X
            dy = GAUGE_CENTER_Y - (y + 0.5)
            radius = math.sqrt(dx * dx + dy * dy)
            if radius < GAUGE_INNER_RADIUS or radius > GAUGE_OUTER_RADIUS:
                continue
            # 1px gaps along each band boundary ray
            if any(
                abs(dx * math.sin(edge) - dy * math.cos(edge)) < 0.8
                for edge in boundaries
            ):
                continue
            theta = math.atan2(dy, dx)
            arc[(x, y)] = 1 + _fear_greed_zone_index(
                round(100 * (1 - theta / math.pi))
            )
    for (x, y), zone in arc.items():
        # Drop lone stubs at band corners that blur the zone edges.
        neighbors = 0
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if arc.get((nx, ny)) == zone:
                neighbors += 1
        if neighbors >= 2:
            fear_greed_bitmap[x, y] = zone


def setup_fear_greed_gauge():
    global fear_greed_bitmap, fear_greed_palette, fear_greed_grid, fear_greed_font
    fear_greed_font = chart_loading_font
    fear_greed_bitmap = displayio.Bitmap(64, 32, 7)
    fear_greed_palette = displayio.Palette(7)
    fear_greed_palette[0] = 0x000000
    fear_greed_palette[GAUGE_WHITE_INDEX] = dim_color(0xFFFFFF, GLOBAL_DIM_LEVEL)
    _build_fear_greed_arc()
    fear_greed_grid = displayio.TileGrid(
        fear_greed_bitmap, pixel_shader=fear_greed_palette
    )
    fear_greed_grid.hidden = True
    matrixportal.display.root_group.append(fear_greed_grid)
    gc.collect()


chart_loading_font = bitmap_font.load_font(FEAR_GREED_FONT)
chart_loading_font.load_glyphs("0123456789 EXTRMFAGDHLNOI")
chart_header_font = bitmap_font.load_font("/fonts/5x8-lean.bdf")
chart_header_font.load_glyphs("0123456789+-.%K")
price_chart_bitmap = displayio.Bitmap(64, 32, 9)
price_chart_palette = displayio.Palette(9)
price_chart_palette[0] = 0x000000
price_chart_palette[1] = dim_color(PRICE_CHART_LINE_COLOR, GLOBAL_DIM_LEVEL)
price_chart_palette[2] = dim_color(PRICE_CHART_UP_COLOR, GLOBAL_DIM_LEVEL)
price_chart_palette[3] = dim_color(PRICE_CHART_DOWN_COLOR, GLOBAL_DIM_LEVEL)
price_chart_palette[4] = dim_color(0xFFFFFF, GLOBAL_DIM_LEVEL)
for chart_color_index, chart_color in enumerate(
    (PRICE_CHART_LINE_COLOR, PRICE_CHART_UP_COLOR, PRICE_CHART_DOWN_COLOR)
):
    price_chart_palette[5 + chart_color_index] = dim_color(
        chart_color, max(1, round(GLOBAL_DIM_LEVEL * 0.4))
    )
price_chart_palette[PRICE_CHART_LOADING_COLOR_INDEX] = dim_color(
    0xFFFFFF, max(1, round(GLOBAL_DIM_LEVEL * 0.4))
)
price_chart_grid = displayio.TileGrid(
    price_chart_bitmap, pixel_shader=price_chart_palette
)
price_chart_grid.hidden = True
matrixportal.display.root_group.append(price_chart_grid)

if FEAR_GREED_ENABLED:
    setup_fear_greed_gauge()

# -----------------------------------------------------------------------------
#                              HELPER FUNCTIONS
# -----------------------------------------------------------------------------
def flash_status_pixel():
    matrixportal.set_text(".", STATUS_PIXEL_INDEX)
    time.sleep(conf_display_update_pixel_duration)
    matrixportal.set_text("", STATUS_PIXEL_INDEX)


def _chart_index(logical_index):
    return (price_chart_start + logical_index) % PRICE_CHART_BUCKET_COUNT


def _append_chart_bucket(price):
    global price_chart_start, price_chart_count, price_chart_revision

    if price_chart_count < PRICE_CHART_BUCKET_COUNT:
        index = _chart_index(price_chart_count)
        price_chart_count += 1
    else:
        price_chart_start = (price_chart_start + 1) % PRICE_CHART_BUCKET_COUNT
        index = _chart_index(price_chart_count - 1)

    price_chart_open[index] = price
    price_chart_high[index] = price
    price_chart_low[index] = price
    price_chart_close[index] = price
    price_chart_revision += 1


def _reset_chart_history():
    global price_chart_start, price_chart_count, price_chart_revision
    price_chart_start = 0
    price_chart_count = 0
    price_chart_revision += 1


def record_chart_price(price, current_time):
    global price_chart_bucket_started, price_chart_revision

    if price_chart_count == 0 or price_chart_bucket_started is None:
        _append_chart_bucket(price)
        price_chart_bucket_started = current_time
    else:
        elapsed = current_time - price_chart_bucket_started
        completed_buckets = int(elapsed // PRICE_CHART_BUCKET_SECONDS)
        if completed_buckets > 0:
            if completed_buckets >= PRICE_CHART_BUCKET_COUNT:
                _reset_chart_history()
                _append_chart_bucket(price)
                price_chart_bucket_started = current_time
            else:
                previous_close = price_chart_close[
                    _chart_index(price_chart_count - 1)
                ]
                for bucket_offset in range(completed_buckets):
                    bucket_price = (
                        price
                        if bucket_offset == completed_buckets - 1
                        else previous_close
                    )
                    _append_chart_bucket(bucket_price)
                price_chart_bucket_started += (
                    completed_buckets * PRICE_CHART_BUCKET_SECONDS
                )
        else:
            index = _chart_index(price_chart_count - 1)
            if price != price_chart_close[index]:
                price_chart_high[index] = max(price_chart_high[index], price)
                price_chart_low[index] = min(price_chart_low[index], price)
                price_chart_close[index] = price
                price_chart_revision += 1

    if chart_visible:
        render_price_chart()


def _chart_x(logical_index, count, capacity):
    slot = capacity - count + logical_index
    return 1 + (slot * 61) // (capacity - 1)


def _chart_y(price, lowest, span):
    return 30 - ((price - lowest) * 21) // span


def _chart_text_width(text, tight=False):
    width = 0
    for character in text:
        glyph = chart_header_font.get_glyph(ord(character))
        if glyph is not None:
            width += (5 if character == "%" else glyph.width) + 1 if tight else glyph.shift_x
    return max(0, width - 1) if tight else width


def _draw_chart_text(text, column, color_index, tight=False):
    text_top = 0
    for character in text:
        glyph = chart_header_font.get_glyph(ord(character))
        if glyph is not None:
            text_top = min(text_top, -glyph.height - glyph.dy)
    for character in text:
        glyph = chart_header_font.get_glyph(ord(character))
        if glyph is None:
            continue
        custom_percent = tight and character == "%"
        width = 5 if custom_percent else glyph.width
        height = 5 if custom_percent else glyph.height
        top = 0 if custom_percent else -glyph.height - glyph.dy - text_top
        for row in range(height):
            for offset in range(width):
                lit = (
                    ("10001", "00010", "00100", "01000", "10001")[row][offset] == "1"
                    if custom_percent else glyph.bitmap[offset, row]
                )
                pixel_x = column + offset + (0 if tight else glyph.dx)
                pixel_y = 1 + top + row
                if lit and 0 <= pixel_x < 64 and 0 <= pixel_y < 8:
                    price_chart_bitmap[pixel_x, pixel_y] = color_index
        column += width + 1 if tight else glyph.shift_x


def _draw_chart_header(first_price, last_price):
    price_text = str(last_price)
    change_text = (
        "{:+.1f}%".format((last_price - first_price) * 100 / first_price)
        if first_price > 0 else ""
    )
    change_width = _chart_text_width(change_text, True)
    if _chart_text_width(price_text) + change_width > 61:
        price_text = "{:.1f}K".format(last_price / 1000)
    _draw_chart_text(price_text, 1, 4)
    _draw_chart_text(change_text, 63 - change_width, 2 if last_price >= first_price else 3, True)


def _draw_chart_line(x0, y0, x1, y1, color_index):
    dx = abs(x1 - x0)
    sx = 1 if x0 < x1 else -1
    dy = -abs(y1 - y0)
    sy = 1 if y0 < y1 else -1
    error = dx + dy

    while True:
        price_chart_bitmap[x0, y0] = color_index
        if x0 == x1 and y0 == y1:
            break
        doubled_error = 2 * error
        if doubled_error >= dy:
            error += dy
            x0 += sx
        if doubled_error <= dx:
            error += dx
            y0 += sy


def _chart_candle(candle_index):
    first = candle_index * 2
    second = min(first + 1, price_chart_count - 1)
    first_index = _chart_index(first)
    second_index = _chart_index(second)
    return (
        price_chart_open[first_index],
        max(price_chart_high[first_index], price_chart_high[second_index]),
        min(price_chart_low[first_index], price_chart_low[second_index]),
        price_chart_close[second_index],
    )


def _chart_close(logical_index):
    if PRICE_CHART_PHOTO_MODE:
        return PRICE_CHART_PHOTO_PRICES[logical_index]
    return price_chart_close[_chart_index(logical_index)]


def render_price_chart():
    global price_chart_render_key
    render_key = (
        PRICE_CHART_PHOTO_MODE,
        PRICE_CHART_PHOTO_PRICES if PRICE_CHART_PHOTO_MODE else price_chart_revision,
        "line" if PRICE_CHART_PHOTO_MODE else conf_display_chart_style,
        conf_display_chart_fill_enabled,
    )
    if render_key == price_chart_render_key:
        return
    _render_price_chart()
    price_chart_render_key = render_key


def _chart_loading_text_width(text):
    width = 0
    cursor = 0
    for character in text:
        glyph = chart_loading_font.get_glyph(ord(character))
        if glyph is None:
            continue
        width = max(width, cursor + glyph.shift_x, cursor + glyph.dx + glyph.width)
        cursor += glyph.shift_x
    return width


def _draw_chart_loading_text(text, column, top_row, color_index):
    text_top = 0
    for character in text:
        glyph = chart_loading_font.get_glyph(ord(character))
        if glyph is not None:
            text_top = min(text_top, -glyph.height - glyph.dy)
    cursor = column
    for character in text:
        glyph = chart_loading_font.get_glyph(ord(character))
        if glyph is None:
            continue
        glyph_y = top_row + (-glyph.height - glyph.dy - text_top)
        for row in range(glyph.height):
            for offset in range(glyph.width):
                if glyph.bitmap[offset, row]:
                    px = cursor + glyph.dx + offset
                    py = glyph_y + row
                    if 0 <= px < 64 and 9 <= py < 31:
                        price_chart_bitmap[px, py] = color_index
        cursor += glyph.shift_x


def _draw_chart_loading_notice(left_column):
    if PRICE_CHART_PHOTO_MODE or price_chart_count >= PRICE_CHART_BUCKET_COUNT:
        return
    label_width = _chart_loading_text_width(PRICE_CHART_LOADING_TEXT)
    if left_column < 1 + label_width + 3:
        return
    _draw_chart_loading_text(
        PRICE_CHART_LOADING_TEXT,
        1,
        PRICE_CHART_LOADING_TOP,
        PRICE_CHART_LOADING_COLOR_INDEX,
    )


def _render_price_chart():
    price_chart_bitmap.fill(0)
    chart_count = (
        len(PRICE_CHART_PHOTO_PRICES) if PRICE_CHART_PHOTO_MODE else price_chart_count
    )
    chart_style = "line" if PRICE_CHART_PHOTO_MODE else conf_display_chart_style
    if chart_count == 0:
        return

    first_price = (
        _chart_close(0) if PRICE_CHART_PHOTO_MODE else price_chart_open[_chart_index(0)]
    )
    _draw_chart_header(first_price, _chart_close(chart_count - 1))

    if chart_style == "candles":
        candle_count = (price_chart_count + 1) // 2
        lowest = None
        highest = None
        for candle_index in range(candle_count):
            _, candle_high, candle_low, _ = _chart_candle(candle_index)
            lowest = candle_low if lowest is None else min(lowest, candle_low)
            highest = candle_high if highest is None else max(highest, candle_high)
    else:
        first_close = _chart_close(0)
        lowest = first_close
        highest = first_close
        for logical_index in range(1, chart_count):
            close = _chart_close(logical_index)
            lowest = min(lowest, close)
            highest = max(highest, close)
    span = max(highest - lowest, 1)

    if chart_style == "candles":
        for candle_index in range(candle_count):
            candle_open, candle_high, candle_low, candle_close = _chart_candle(
                candle_index
            )
            column = _chart_x(
                candle_index,
                candle_count,
                PRICE_CHART_BUCKET_COUNT // 2,
            )
            color_index = 2 if candle_close >= candle_open else 3
            high_y = _chart_y(candle_high, lowest, span)
            low_y = _chart_y(candle_low, lowest, span)
            open_y = _chart_y(candle_open, lowest, span)
            close_y = _chart_y(candle_close, lowest, span)
            for row in range(high_y, low_y + 1):
                price_chart_bitmap[column, row] = color_index
            for row in range(min(open_y, close_y), max(open_y, close_y) + 1):
                price_chart_bitmap[min(column + 1, 63), row] = color_index
        _draw_chart_loading_notice(
            _chart_x(0, candle_count, PRICE_CHART_BUCKET_COUNT // 2)
        )
        return

    first_close = first_price
    last_close = _chart_close(chart_count - 1)
    line_color_index = 2 if last_close >= first_close else 3
    previous_x = None
    previous_y = None
    if conf_display_chart_fill_enabled:
        for logical_index in range(chart_count):
            column = _chart_x(logical_index, chart_count, PRICE_CHART_BUCKET_COUNT)
            row = _chart_y(_chart_close(logical_index), lowest, span)
            start_column = column if previous_x is None else previous_x
            for fill_column in range(start_column, column + 1):
                fill_top = row if previous_x is None or column == previous_x else round(
                    previous_y + (row - previous_y) * (fill_column - previous_x) / (column - previous_x)
                )
                for fill_row in range(fill_top, 31):
                    price_chart_bitmap[fill_column, fill_row] = line_color_index + 4
            previous_x = column
            previous_y = row
    previous_x = None
    previous_y = None
    for logical_index in range(chart_count):
        column = _chart_x(
            logical_index,
            chart_count,
            PRICE_CHART_BUCKET_COUNT,
        )
        row = _chart_y(_chart_close(logical_index), lowest, span)
        if previous_x is None:
            price_chart_bitmap[column, row] = line_color_index
        else:
            _draw_chart_line(previous_x, previous_y, column, row, line_color_index)
        previous_x = column
        previous_y = row
    _draw_chart_loading_notice(
        _chart_x(0, chart_count, PRICE_CHART_BUCKET_COUNT)
    )


def _parse_chart_price(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        parsed = int(round(float(value)))
    except (ValueError, TypeError):
        return None
    return parsed if parsed > 0 else None


def _parse_chart_bucket(entry):
    if isinstance(entry, dict):
        single = entry.get("price")
        if single is None and "open" not in entry and "o" not in entry:
            single = entry.get("close", entry.get("c"))
        if single is not None and "open" not in entry and "o" not in entry:
            price = _parse_chart_price(single)
            return (price, price, price, price) if price is not None else None
        raw = (
            entry.get("open", entry.get("o")),
            entry.get("high", entry.get("h")),
            entry.get("low", entry.get("l")),
            entry.get("close", entry.get("c")),
        )
    elif isinstance(entry, (list, tuple)) and len(entry) >= 4:
        raw = (entry[0], entry[1], entry[2], entry[3])
    else:
        price = _parse_chart_price(entry)
        return (price, price, price, price) if price is not None else None

    values = tuple(_parse_chart_price(item) for item in raw)
    if any(item is None for item in values):
        return None
    bucket_open, bucket_high, bucket_low, bucket_close = values
    return (
        bucket_open,
        max(bucket_open, bucket_high, bucket_low, bucket_close),
        min(bucket_open, bucket_high, bucket_low, bucket_close),
        bucket_close,
    )


def seed_chart_history(payload, current_time):
    """Populate the 24h chart ring buffer from oldest-to-newest prices or OHLC buckets."""
    global price_chart_start, price_chart_count
    global price_chart_bucket_started, price_chart_revision

    entries = payload
    if isinstance(payload, dict):
        entries = None
        for key in ("buckets", "candles", "history", "prices"):
            if key in payload:
                entries = payload[key]
                break
    if not isinstance(entries, (list, tuple)):
        return 0

    parsed = []
    for entry in entries:
        bucket = _parse_chart_bucket(entry)
        if bucket is not None:
            parsed.append(bucket)
    if not parsed:
        return 0

    if len(parsed) > PRICE_CHART_BUCKET_COUNT:
        parsed = parsed[-PRICE_CHART_BUCKET_COUNT:]

    price_chart_start = 0
    price_chart_count = len(parsed)
    for index, (bucket_open, bucket_high, bucket_low, bucket_close) in enumerate(parsed):
        price_chart_open[index] = bucket_open
        price_chart_high[index] = bucket_high
        price_chart_low[index] = bucket_low
        price_chart_close[index] = bucket_close
    price_chart_bucket_started = current_time
    price_chart_revision += 1
    if chart_visible:
        render_price_chart()
    return price_chart_count


def fetch_chart_history():
    """Optional hook: fetch 24h price history from api_chart_history_url if configured."""
    if not api_chart_history_url:
        return None
    response = None
    try:
        body = json.dumps(
            {
                "device_id": device_id,
                "device_key": device_api_key,
                "buckets": PRICE_CHART_BUCKET_COUNT,
                "bucket_seconds": PRICE_CHART_BUCKET_SECONDS,
            }
        )
        response = matrixportal.network.requests.post(
            api_chart_history_url,
            data=body,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        if response.status_code != 200:
            timed_print("Chart history bad status:", response.status_code)
            return None
        return response.json()
    except (OSError, ValueError, TypeError) as e:
        timed_print("Chart history Err:", e)
        return None
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass


def maybe_backfill_chart_history(current_time):
    """Run the optional 24h chart backfill hook once when configured."""
    global price_chart_backfill_attempted
    if (
        not conf_display_chart_enabled
        or not api_chart_history_url
        or price_chart_backfill_attempted
        or price_chart_count >= PRICE_CHART_BUCKET_COUNT
    ):
        return 0
    price_chart_backfill_attempted = True
    payload = fetch_chart_history()
    loaded = seed_chart_history(payload, current_time) if payload is not None else 0
    if loaded:
        timed_print(f"Chart history backfilled: {loaded} buckets")
    return loaded



def fetch_data_from_api():
    """Fetch main metrics, authenticating via device_id and api_key."""
    global api_failure_count
    try:
        # Build JSON payload
        body = json.dumps(
            {
                "device_id": device_id,
                "device_key": device_api_key,
            }
        )
        # POST via the underlying requests session, with a timeout
        response = matrixportal.network.requests.post(
            api_current_base_url,
            data=body,
            headers={"Content-Type": "application/json"},
            timeout=5,
        )

        # If server returns something other than HTTP 200, bail out early
        if response.status_code != 200:
            timed_print("Bad HTTP status:", response.status_code, "↔", response.text)
            response.close()
            return None, None, None

        # Attempt to parse JSON, logging raw text on failure
        try:
            data = response.json()
        except ValueError as e:
            timed_print("JSON parse error:", e)
            timed_print("Raw response:", response.text)
            response.close()
            return None, None, None

        btc_price = None
        block_height = None
        moscow_time = None

        for metric in data:
            name = metric.get("metric_name")
            value_str = metric.get("metric_value")
            try:
                value = int(value_str)
            except (ValueError, TypeError):
                value = None
            if name == "block_height":
                block_height = value
            elif name == "btc_price":
                btc_price = value
            elif name == "moscow_time":
                moscow_time = value
        if btc_price is None or block_height is None or moscow_time is None:
            raise ValueError("Missing required metrics")
        api_failure_count = 0
        if conf_status_pixel_enabled:
            flash_status_pixel()
        return btc_price, block_height, moscow_time
    except OSError as e:
        # Retry once if connect still in progress
        if getattr(e, "errno", None) == errno.EINPROGRESS:
            timed_print("Connect in progress; retrying…")
            time.sleep(1)
            return fetch_data_from_api()
        timed_print("Market Data Err:", e)
        api_failure_count += 1
        if api_failure_count >= device_max_failures_before_reboot:
            timed_print("Exceeded API errors, rebooting…")
            microcontroller.reset()
    finally:
        try:
            response.close()
        except NameError:
            pass
    return None, None, None


def fetch_ticker_data():
    """Fetch scrolling ticker text, authenticating via device_id and api_key."""
    global ticker_failure_count
    try:
        # Build the auth payload
        body = json.dumps(
            {
                "device_id": device_id,
                "device_key": device_api_key,
            }
        )

        # 1) POST and check HTTP status
        response = matrixportal.network.requests.post(
            api_current_ticker_url,
            data=body,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        if response.status_code != 200:
            # Log non-200 pages (HTML error, etc.) and bail
            timed_print("Bad ticker status:", response.status_code, "↔", response.text)
            response.close()
            return None

        # 2) Extract and validate text, catching our own ValueError
        try:
            ticker_text = response.text.strip()
            # Strip surrounding quotes if present
            if ticker_text.startswith('"') and ticker_text.endswith('"'):
                ticker_text = ticker_text.strip('"')
            if not ticker_text:
                raise ValueError("Ticker Data Empty")
        except ValueError as e:
            timed_print("Ticker parse error:", e)
            timed_print("Raw ticker payload:", response.text)
            response.close()
            return None

        # On success, reset failure count and flash the status pixel
        ticker_failure_count = 0
        if conf_status_pixel_enabled:
            flash_status_pixel()
        return ticker_text

    except OSError as e:
        # Existing retry/reboot logic remains unchanged
        if getattr(e, "errno", None) == errno.EINPROGRESS:
            timed_print("Ticker connect in progress; retrying…")
            time.sleep(1)
            return fetch_ticker_data()
        timed_print("Ticker Data Err:", e)
        ticker_failure_count += 1
        if ticker_failure_count >= device_max_failures_before_reboot:
            timed_print("Exceeded API errors, rebooting…")
            microcontroller.reset()

    finally:
        try:
            response.close()
        except NameError:
            pass

    return None


def update_time_display(force=False):
    global current_time_display
    try:
        # Get the current local time
        local_time = get_local_time_struct()
        hour = local_time.tm_hour
        minute = local_time.tm_min

        # Format time as HHMM
        formatted_time = f"{hour:02d}{minute:02d}"

        # Update the display only if the time has changed or if forced
        if force or (formatted_time != current_time_display):
            current_time_display = formatted_time
            matrixportal.set_text(formatted_time, TIME_TEXT_INDEX)
            timed_print(f"Updated Time Display: {formatted_time}")
    except Exception as e:
        # In case of error, display a placeholder and log the error
        matrixportal.set_text("----", TIME_TEXT_INDEX)
        timed_print(f"Time Update Error: {e}")


def fetch_fear_greed_index():
    """Fetch the latest Fear & Greed index (0-100) from alternative.me."""
    response = None
    try:
        response = matrixportal.network.requests.get(
            FEAR_GREED_API_URL, timeout=10
        )
        if response.status_code != 200:
            timed_print("Fear & Greed bad status:", response.status_code)
            return None
        value = int(response.json()["data"][0]["value"])
        if 0 <= value <= 100:
            return value
        timed_print("Fear & Greed value out of range:", value)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
        timed_print("Fear & Greed Err:", e)
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass
    return None


def _measure_gauge_text(text):
    width = 0
    cursor = 0
    top = 0
    for character in text:
        glyph = fear_greed_font.get_glyph(ord(character))
        if glyph is None:
            continue
        top = min(top, -glyph.height - glyph.dy)
        width = max(width, cursor + glyph.shift_x, cursor + glyph.dx + glyph.width)
        cursor += glyph.shift_x
    return width, top


def _draw_gauge_text(text, x, top, color_index):
    """Blit BDF glyphs into the gauge bitmap with the text's top at `top`."""
    _, text_top = _measure_gauge_text(text)
    cursor = x
    for character in text:
        glyph = fear_greed_font.get_glyph(ord(character))
        if glyph is None:
            continue
        glyph_y = top + (-glyph.height - glyph.dy - text_top)
        for row in range(glyph.height):
            for column in range(glyph.width):
                if glyph.bitmap[column, row]:
                    px = cursor + glyph.dx + column
                    py = glyph_y + row
                    if 0 <= px < 64 and 0 <= py < 32:
                        fear_greed_bitmap[px, py] = color_index
        cursor += glyph.shift_x


def render_fear_greed_gauge():
    value = fear_greed_value
    active = _fear_greed_zone_index(value)
    idle_level = max(1, round(GLOBAL_DIM_LEVEL * FEAR_GREED_IDLE_DIM_LEVEL / 10))
    for index, zone in enumerate(FEAR_GREED_ZONES):
        level = GLOBAL_DIM_LEVEL if index == active else idle_level
        fear_greed_palette[1 + index] = dim_color(zone[2], level)
    fear_greed_palette[GAUGE_LABEL_INDEX] = dim_color(
        FEAR_GREED_ZONES[active][2], GLOBAL_DIM_LEVEL
    )

    # Clear the needle area inside the arc and the text row beneath it.
    inner_squared = GAUGE_INNER_RADIUS * GAUGE_INNER_RADIUS
    for y in range(32):
        for x in range(64):
            if y > GAUGE_CENTER_Y:
                fear_greed_bitmap[x, y] = 0
                continue
            dx = x + 0.5 - GAUGE_CENTER_X
            dy = GAUGE_CENTER_Y - (y + 0.5)
            if dx * dx + dy * dy < inner_squared:
                fear_greed_bitmap[x, y] = 0

    angle = _gauge_angle(value)
    for step in range(GAUGE_NEEDLE_LENGTH * 4 + 1):
        distance = step / 4
        x = math.floor(GAUGE_CENTER_X + math.cos(angle) * distance)
        y = math.floor(GAUGE_CENTER_Y - math.sin(angle) * distance)
        if 0 <= x < 64 and 0 <= y < 32:
            fear_greed_bitmap[x, y] = GAUGE_WHITE_INDEX
    for x, y in GAUGE_HUB:
        fear_greed_bitmap[x, y] = GAUGE_WHITE_INDEX

    number = str(value)
    label = FEAR_GREED_ZONES[active][1]
    number_width, _ = _measure_gauge_text(number + " ")
    label_width, _ = _measure_gauge_text(label)
    start_x = max(0, (64 - number_width - label_width) // 2)
    _draw_gauge_text(number, start_x, GAUGE_TEXT_TOP, GAUGE_WHITE_INDEX)
    _draw_gauge_text(label, start_x + number_width, GAUGE_TEXT_TOP, GAUGE_LABEL_INDEX)


def update_fear_greed(current_time):
    """Refresh the index independently of the display rotation."""
    global fear_greed_value, last_fear_greed_fetch

    if not FEAR_GREED_ENABLED:
        return

    if (
        last_fear_greed_fetch is None
        or current_time - last_fear_greed_fetch >= FEAR_GREED_REFRESH_INTERVAL
    ):
        value = fetch_fear_greed_index()
        last_fear_greed_fetch = current_time
        if value is not None:
            timed_print(f"Fear & Greed index: {value}")
            if value != fear_greed_value:
                fear_greed_value = value
                if fear_greed_visible:
                    render_fear_greed_gauge()


def update_display_mode(current_time):
    global display_mode, display_mode_started, fear_greed_visible, chart_visible

    gauge_ready = FEAR_GREED_ENABLED and fear_greed_value is not None
    chart_ready = conf_display_chart_enabled and (
        price_chart_count > 0
        or PRICE_CHART_PHOTO_MODE and len(PRICE_CHART_PHOTO_PRICES) > 0
    )
    gauge_duration = max(int(FEAR_GREED_SHOW_FOR), 1) if gauge_ready else 0
    chart_duration = max(int(conf_display_chart_duration), 1) if chart_ready else 0
    dashboard_duration = max(
        int(FEAR_GREED_SHOW_EVERY) - gauge_duration - chart_duration, 1
    )
    elapsed = current_time - display_mode_started
    next_mode = display_mode

    if PRICE_CHART_PHOTO_MODE and chart_ready:
        next_mode = "24h chart"
    elif FEAR_GREED_PHOTO_MODE and gauge_ready:
        next_mode = "fear & greed"
    elif display_mode == "dashboard":
        if elapsed >= dashboard_duration:
            if chart_ready:
                next_mode = "24h chart"
            elif gauge_ready:
                next_mode = "fear & greed"
    elif display_mode == "24h chart":
        if not chart_ready or elapsed >= chart_duration:
            next_mode = "fear & greed" if gauge_ready else "dashboard"
    elif not gauge_ready or elapsed >= gauge_duration:
        next_mode = "dashboard"

    if next_mode != display_mode:
        display_mode = next_mode
        display_mode_started = current_time
        fear_greed_visible = display_mode == "fear & greed"
        chart_visible = display_mode == "24h chart"
        if fear_greed_visible:
            render_fear_greed_gauge()
        elif chart_visible:
            render_price_chart()
        timed_print("Display mode:", display_mode)

    if fear_greed_grid is not None:
        fear_greed_grid.hidden = not fear_greed_visible
    price_chart_grid.hidden = not chart_visible
    for layer in matrixportal.display.root_group:
        if layer is not fear_greed_grid and layer is not price_chart_grid:
            layer.hidden = display_mode != "dashboard"


def maybe_collect_garbage(current_time):
    global last_gc_check
    if current_time - last_gc_check >= GC_CHECK_INTERVAL:
        free_mem = gc.mem_free()
        allocated = gc.mem_alloc()
        total = free_mem + allocated
        if total > 0:
            free_percent = (free_mem / total) * 100.0
            timed_print(f"Memory Check: {free_percent:.2f}% free")
            if free_percent < FREE_MEMORY_THRESHOLD:
                gc.collect()
                timed_print(f"GC processed. Current Mem {gc.mem_free()} bytes.")
        last_gc_check = current_time


# -------- OTA CONFIG (edit repo info only) --------
OTA_ENABLED = True
OTA_CHECK_INTERVAL = 3600  # seconds
OTA_REPO_BASE = "https://raw.githubusercontent.com/GingerSherpa/BlockTron/main/Source/"  # <-- set
OTA_TARGETS = {
    "code.py": f"{OTA_REPO_BASE}/code.py",
    "boot.py": f"{OTA_REPO_BASE}/boot.py",
    "version_history.txt": f"{OTA_REPO_BASE}/version_history.txt",
}
_OTA_STAGE_FILE = "/ota_stage.json"
_OTA_CONFIRM_FILE = "/ota_confirmed"

def _ota_exists(p):
    try:
        os.stat(p)
        return True
    except OSError:
        return False

def ota_mark_success():
    try:
        if microcontroller.nvm[0] == 2:
            microcontroller.nvm[0] = 0
            microcontroller.nvm[1] = 0
            timed_print("OTA: confirmed restarting in 5 seconds")
            time.sleep(5)
            microcontroller.reset()
    except Exception as e:
        timed_print("OTA confirm err:", e)

def _http_get(url, stream=False, timeout=10):
    # Use the same session your code already uses
    resp = matrixportal.network.requests.get(url, timeout=timeout)
    return resp

def _download_to_temp(name, url):
    resp = None
    try:
        resp = _http_get(url, timeout=20)
        if resp.status_code != 200:
            timed_print("OTA GET fail", name, resp.status_code)
            return False
        data = resp.content  # small text files; safe to buffer
        if not data or len(data) < 32:
            timed_print("OTA too small", name, len(data))
            return False
        # very light sanity check on code files
        if name.endswith(".py") and (b"import " not in data):
            timed_print("OTA sanity fail", name)
            return False
        with open(name + ".new", "wb") as f:
            f.write(data)
        timed_print("OTA fetched", name, len(data), "bytes")
        return True
    except Exception as e:
        timed_print("OTA fetch err:", name, e)
        return False
    finally:
        try:
            if resp:
                resp.close()
        except Exception:
            pass

def _local_version_txt():
    try:
        with open("/version_history.txt", "rb") as f:
            return f.read()
    except Exception:
        return b""

def _remote_version_txt():
    resp = None
    try:
        url = OTA_TARGETS["version_history.txt"]
        resp = _http_get(url, timeout=10)
        if resp.status_code == 200:
            return resp.content
    except Exception:
        pass
    finally:
        try:
            if resp:
                resp.close()
        except Exception:
            pass
    return None

def check_for_update_and_stage():
    if not OTA_ENABLED:
        return
    remote = _remote_version_txt()
    if not remote or remote == _local_version_txt():
        timed_print("OTA: No version change detected")
        return
    timed_print("OTA: version change detected; rebooting into download mode")
    microcontroller.nvm[0] = 1      # tell boot.py to disable MSC on next boot
    microcontroller.reset()

def ota_download_stage_if_needed():
    if microcontroller.nvm[0] != 1:
        return
    # MSC is already off (boot.py). Now we can write.
    try:
        storage.remount("/", False)
    except Exception as e:
        timed_print("OTA: remount RW failed:", e)
        microcontroller.nvm[0] = 0
        return

    ok = True
    for name, url in OTA_TARGETS.items():
        ok &= _download_to_temp(name, url)
    if not ok:
        timed_print("OTA: download failed; aborting")
        for name in OTA_TARGETS.keys():
            try: os.remove(name + ".new")
            except Exception: pass
        microcontroller.nvm[0] = 0
        try: storage.remount("/", True)
        except Exception: pass
        return

    with open(_OTA_STAGE_FILE, "w") as f:
        json.dump({"files": list(OTA_TARGETS.keys())}, f)
    try: storage.remount("/", True)
    except Exception: pass

    timed_print("OTA: staged; rebooting for atomic swap")
    microcontroller.nvm[0] = 3      # boot.py will atomically swap and set verify
    microcontroller.reset()

# Call once early on successful startup to confirm new build, if any
ota_mark_success()
ota_download_stage_if_needed()

# -----------------------------------------------------------------------------
#                                   MAIN LOOP
# -----------------------------------------------------------------------------
while True:
    current_time = time.monotonic()

    maybe_backfill_chart_history(current_time)

    # Fetch market data periodically
    if (
        (current_time - last_data_fetch >= conf_api_btc_price_refresh_interval)
        or (last_displayed_btc_price is None)
        or (last_displayed_block_height is None)
    ):
        btc_price, block_height, moscow_time = fetch_data_from_api()
        if (
            btc_price is not None
            and block_height is not None
            and moscow_time is not None
        ):
            record_chart_price(btc_price, time.monotonic())
            # Update display if the values have changed
            if btc_price != last_displayed_btc_price:
                matrixportal.set_text(f"{btc_price}", PRICE_TEXT_INDEX)
                last_displayed_btc_price = btc_price
            if block_height != last_displayed_block_height:
                matrixportal.set_text(f"{block_height}", BLOCKHEIGHT_TEXT_INDEX)
                last_displayed_block_height = block_height
            if conf_display_enable_moscow_time:
                if moscow_time != last_displayed_moscow_time:
                    matrixportal.set_text(f"{moscow_time}", MOSCOW_TEXT_INDEX)
                    last_displayed_moscow_time = moscow_time
            else:
                matrixportal.set_text("", MOSCOW_TEXT_INDEX)
                last_displayed_moscow_time = None
            timed_print(
                f"Fetched Data: BTC={btc_price}, BlockHeight={block_height}, MoscowTime={moscow_time}"
            )
        else:
            # Display errors if data is missing, and force a repaint on next good fetch
            if btc_price is None:
                matrixportal.set_text("Price Err", PRICE_TEXT_INDEX)
                last_displayed_btc_price = None
            if block_height is None:
                matrixportal.set_text("Blk Err", BLOCKHEIGHT_TEXT_INDEX)
                last_displayed_block_height = None
            if moscow_time is None:
                matrixportal.set_text("Err", MOSCOW_TEXT_INDEX)
                last_displayed_moscow_time = None
        last_data_fetch = current_time
    update_fear_greed(current_time)
    current_time = time.monotonic()
    update_display_mode(current_time)
    # **Conditional Display: Ticker or Time**
    if conf_display_ticker_enabled and display_mode == "dashboard":
        # Check if it's time to fetch and scroll the ticker
        if current_time - last_ticker_update >= conf_api_ticker_refresh_interval:
            # Fetch and set the ticker message
            new_ticker_message = fetch_ticker_data()
            if new_ticker_message:
                ticker_message = new_ticker_message
                # **Clear the time display before scrolling the ticker**
                matrixportal.set_text("", TIME_TEXT_INDEX)

                matrixportal.set_text(f"{ticker_message}", TICKER_TEXT_INDEX)
                timed_print(f"Updated Ticker: {ticker_message}")
            else:
                if ticker_message is None:
                    matrixportal.set_text("Ticker Err", TICKER_TEXT_INDEX)
                else:
                    timed_print("Keeping old ticker due to fetch error.")
                ticker_message = None
            # Scroll the ticker text (blocking call)
            matrixportal.scroll_text(conf_display_ticker_speed)
            last_ticker_update = current_time

            # **Re-display the time after scrolling**
            if conf_display_enable_clock:
                update_time_display(force=True)
                last_time_update = current_time  # Reset time update timer
    if conf_display_enable_clock and display_mode == "dashboard":
        # If we've just re‐enabled (current_time_display was cleared),
        # or 5 seconds have passed, redraw the clock:
        if current_time_display is None or (current_time - last_time_update) >= 5:
            update_time_display()
            last_time_update = current_time
    else:
        # If disabling, clear the display once:
        if current_time_display is not None:
            matrixportal.set_text("", TIME_TEXT_INDEX)
            current_time_display = None
    # Periodically fetch cloud settings
    if current_time - last_settings_fetch >= api_settings_refresh_interval:
        fetch_cloud_settings()
        last_settings_fetch = current_time
    # Check for garbage collection
    maybe_collect_garbage(current_time)

    # Periodic OTA check
    if OTA_ENABLED and (current_time - last_ota_check) >= OTA_CHECK_INTERVAL:
        check_for_update_and_stage()
        last_ota_check = current_time

    time.sleep(device_button_check_interval)
