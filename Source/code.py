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
import random
import displayio
try:
    import bitmaptools
except ImportError:
    bitmaptools = None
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
DASHBOARD_TEXT_COLORS = (
    (PRICE_TEXT_INDEX, PRICE_COLOR),
    (BLOCKHEIGHT_TEXT_INDEX, BLOCKHEIGHT_COLOR),
    (MOSCOW_TEXT_INDEX, MOSCOW_COLOR),
    (STATUS_PIXEL_INDEX, STATUS_PIXEL_COLOR),
    (TICKER_TEXT_INDEX, TICKER_COLOR),
    (TIME_TEXT_INDEX, TIME_COLOR),
)

# ------------------------- Auto Night Dimming ---------------------------------
# Optional schedule to automatically lower LED brightness overnight.
NIGHT_DIM_ENABLED = False       # Set True (or enable via cloud settings) to activate
NIGHT_DIM_START_HOUR = 23       # Local hour (0-23) when night dimming begins
NIGHT_DIM_END_HOUR = 7          # Local hour (0-23) when normal brightness resumes
NIGHT_DIM_LEVEL = 2             # Brightness level (1..10) during night hours
NIGHT_DIM_CHECK_INTERVAL = 60   # Seconds between night-dim schedule checks

# ------------------------- Network Stats Screens ------------------------------
# Shared 64x32 bitmap rotates Halving Countdown, Mempool Fees, and Difficulty
# Adjustment screens alongside the dashboard, 24h chart, and Fear & Greed gauge.
HALVING_ENABLED = True
HALVING_SHOW_FOR = 25           # Seconds the halving countdown stays on screen
HALVING_INTERVAL = 210000       # Blocks per Bitcoin halving epoch

MEMPOOL_ENABLED = True
MEMPOOL_SHOW_FOR = 20           # Seconds the mempool fees screen stays on screen
MEMPOOL_REFRESH_INTERVAL = 180  # Seconds between mempool.space fee fetches
MEMPOOL_FEES_API_URL = "https://mempool.space/api/v1/fees/recommended"

DIFFICULTY_ENABLED = True
DIFFICULTY_SHOW_FOR = 20        # Seconds the difficulty gauge stays on screen
DIFFICULTY_REFRESH_INTERVAL = 900  # Seconds between mempool.space difficulty fetches
DIFFICULTY_API_URL = "https://mempool.space/api/v1/difficulty-adjustment"

BLOCK_1M_ENABLED = True
BLOCK_1M_SHOW_FOR = 12          # Seconds the Block 1M countdown stays on screen
BLOCK_1M_TARGET = 1000000       # Millionth Bitcoin block target
BLOCK_1M_CELEBRATE_BLOCKS = 1000  # Keep celebration active for 1000 blocks after 1M

HASHRATE_ENABLED = True
HASHRATE_SHOW_FOR = 12          # Seconds the hashrate sparkline stays on screen
HASHRATE_REFRESH_INTERVAL = 3600  # Seconds between mempool.space hashrate fetches
HASHRATE_API_URL = "https://mempool.space/api/v1/mining/hashrate/1m"

LIGHTNING_ENABLED = True
LIGHTNING_SHOW_FOR = 12         # Seconds the Lightning stats screen stays on screen
LIGHTNING_REFRESH_INTERVAL = 3600  # Seconds between mempool.space Lightning fetches
LIGHTNING_API_URL = "https://mempool.space/api/v1/lightning/statistics/latest"

ATH_ENABLED = True
ATH_SHOW_FOR = 15               # Seconds the ALL TIME HIGH banner stays on screen
ATH_REFRESH_INTERVAL = 21600    # Refresh baseline ATH every 6 hours
ATH_FLOOR_USD = 126080          # Known historical USD ATH floor (prevents false triggers)
ATH_CELEBRATE_DURATION = 86400  # Keep ATH slot in rotation for 24h after a new record
ATH_RETRIGGER_COOLDOWN = 900    # Min seconds between immediate breakout interrupts
ATH_RETRIGGER_MIN_STEP_PCT = 0.5  # Or re-interrupt early if price jumps >= +0.5%
ATH_PREVIEW_PRICE = None        # Optional USD integer override to preview, e.g. 127450
ATH_COINGECKO_API_URL = (
    "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=bitcoin"
)
ATH_COINPAPRIKA_API_URL = "https://api.coinpaprika.com/v1/tickers/btc-bitcoin"

# Reconcile server ticker segments (FGI, Fast Fee, Diff Adj, Hash, Diff, ATH, 24h Chg)
# with the device's live screen data so the scroll always agrees with the screens.
TICKER_SYNC_WITH_SCREENS = True
TICKER_SYNC_MIN_CHART_BUCKETS = 40  # ~20h of 30-min buckets before overriding 24h Chg

# Minimum seconds to stay on the main dashboard each cycle when many feature
# screens are enabled, plus a calm post-scroll dwell so the display never cuts
# away the instant a blocking ticker scroll finishes.
DASHBOARD_MIN_SHOW_FOR = 40
DASHBOARD_POST_TICKER_HOLD = 30

# ------------------------- Macro & Sound-Money Screens ------------------------
US_DEBT_ENABLED = True
US_DEBT_SHOW_FOR = 12             # Seconds the US National Debt screen stays on screen
US_DEBT_REFRESH_INTERVAL = 21600  # Refresh every 6 hours (Treasury updates once per business day)
US_DEBT_API_URL = (
    "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/"
    "accounting/od/debt_to_penny?fields=record_date,tot_pub_debt_out_amt"
    "&sort=-record_date&page[size]=1"
)

BTC_GOLD_ENABLED = True
BTC_GOLD_SHOW_FOR = 12            # Seconds the BTC/Gold ratio + flippening screen stays on screen
BTC_GOLD_HISTORY_ENABLED = True
BTC_GOLD_HISTORY_SHOW_FOR = 12    # Seconds the cycling BTC vs Gold historical card stays on screen
GOLD_REFRESH_INTERVAL = 1800      # Refresh gold spot + 5y monthly history every 30 minutes
GOLD_TOTAL_TROY_OZ = 6953000000.0  # ~216,265 tonnes above-ground gold supply (~6.953B troy oz)
GOLD_YAHOO_API_URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/PAXG-USD?range=5y&interval=1mo"
)
GOLD_COINGECKO_API_URL = (
    "https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd"
)
GOLD_COINPAPRIKA_API_URL = "https://api.coinpaprika.com/v1/tickers/paxg-pax-gold"

BTC_PRICE_HISTORY_ENABLED = True
BTC_PRICE_HISTORY_SHOW_FOR = 12   # Seconds the 1Y-4Y BTC History table stays on screen
BTC_PRICE_HISTORY_REFRESH_INTERVAL = 21600  # Refresh historical BTC prices every 6 hours
BTC_HISTORICAL_PRICE_API_URL = (
    "https://mempool.space/api/v1/historical-price?currency=USD&timestamp="
)

SUPPLY_ENABLED = True
SUPPLY_SHOW_FOR = 12              # Seconds the 21M Supply Scarcity screen stays on screen

SATS_USD_ENABLED = True
SATS_USD_SHOW_FOR = 12            # Seconds the Sats per Dollar screen stays on screen

# ------------------------- Bitcoin Obituaries Screen --------------------------
# Randomly picks one historic "Bitcoin is dead" obituary per rotation from
# bitcoindeaths.com (falling back to bitcoinsdead.com). Displays the live total
# obituary count, BTC price on that date, a non-religious headstone + date, and
# optionally scrolls the real quote (falling back to the headline when > 220
# chars so quotes are never awkwardly truncated mid-thought).
OBITUARY_ENABLED = True
OBITUARY_SHOW_FOR = 12            # Static fallback duration (s) when quote ticker is disabled
OBITUARY_QUOTE_TICKER_ENABLED = True  # True: scroll publisher + quote/headline; False: static publisher
OBITUARY_QUOTE_MAX_CHARS = 220    # Quotes <= this length scroll in full; longer quotes use the headline
OBITUARY_TICKER_PAUSE = 1.2       # Seconds to pause at x=2 before scrolling begins
OBITUARY_TICKER_TAIL_PX = 10      # Extra pixels to scroll past left edge before finishing
OBITUARY_TICKER_MAX_DURATION = 35 # Safety ceiling (s) for a single obituary scroll pass
OBITUARY_REFRESH_INTERVAL = 21600 # Refresh a fresh batch of obituaries every 6 hours
OBITUARY_MIN_BATCH_REFRESH = 1800 # Min seconds between fresh-year fetches once a batch is exhausted
OBITUARY_FIRST_YEAR = 2010
OBITUARY_API_URL = "https://bitcoindeaths.com/api/obituaries"
OBITUARY_STATS_URL = "https://bitcoindeaths.com/bitcoin-obituaries-stats.json"
OBITUARY_FALLBACK_API_URL = "https://bitcoinsdead.com/api/stats"

MONTH_ABBR = (
    "", "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
)

MACRO_ICONS = {
    "us_flag": (
        "BBBBRRRRR",
        "BWBBWWWWW",
        "BBWBRRRRR",
        "BBBBWWWWW",
        "RRRRRRRRR",
        "WWWWWWWWW",
        "RRRRRRRRR",
    ),
    "gold_bars": (
        "..YYYYY..",
        ".YYYYYYY.",
        ".........",
        "YYYY.YYYY",
        "YYYY.YYYY",
        ".........",
    ),
    "btc_coin": (
        "..O.O..",
        ".OOOO..",
        "..O..O.",
        "..OOO..",
        "..O..O.",
        ".OOOO..",
        "..O.O..",
    ),
    "gold_bars_7": (
        "..YYY..",
        ".YYYYY.",
        ".......",
        "YYY.YYY",
        "YYY.YYY",
        ".......",
    ),
    "obituary_stone": (
        "..WWWWW..",
        ".WDDDDDW.",
        ".WDOOODW.",
        ".WDDDDDW.",
        ".WDWWWDW.",
        ".WDDDDDW.",
        "WWWWWWWWW",
    ),
    "obituary_hash": (
        ".R.R.",
        "RRRRR",
        ".R.R.",
        "RRRRR",
        ".R.R.",
    ),
}

# ------------------------- Nostr Zap Counter & Notifier -----------------------
# Supply your npub via ZAP_OWNER_NPUB in Source/settings.toml (preferred),
# cloud settings (conf_zap_owner_npub), or ZAP_OWNER_NPUB below.
# Zap figures come from https://zap.observer (polled >= 60s per API terms).
ZAP_ENABLED = True
ZAP_OWNER_NPUB = ""             # Optional fallback npub1... if not in settings.toml
ZAP_STATS_RANGE = "24h"         # Rolling stats window: "24h", "7d", or "30d"
ZAP_VALID_RANGES = ("24h", "7d", "30d")
ZAP_SHOW_FOR = 15               # Seconds the Zap Counter stats screen stays on screen
ZAP_POLL_INTERVAL = 90          # Seconds between zap.observer polls (min 60s enforced)
ZAP_ALERT_ENABLED = True        # Immediately interrupt on newly received zaps
ZAP_ALERT_DURATION = 12         # Seconds each live NEW ZAP alert stays on screen
ZAP_FEED_LIMIT = 10             # Recent received zaps fetched per poll (memory-safe)
ZAP_MAX_SEEN_IDS = 120          # Bounded dedupe window for seen zap receipt IDs
ZAP_MAX_PENDING_ALERTS = 10     # Bounded queue for simultaneous incoming zap alerts
ZAP_OBSERVER_BASE_URL = "https://zap.observer"
ZAP_STATS_API_TEMPLATE = ZAP_OBSERVER_BASE_URL + "/api/p/{npub}?range={range}"
ZAP_FEED_API_TEMPLATE = (
    ZAP_OBSERVER_BASE_URL
    + "/api/feed?npub={npub}&dir=received&range={range}&limit={limit}"
)
ZAP_BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
ZAP_PHOTO_MODE = False          # Set True to hold sample Zap Counter screen for photos
ZAP_PHOTO_SAMPLE = (21450, 14, "24H", "SATOSHI", (2100, "CHESTER", "GM"))
ZAP_PREVIEW_ALERT = None        # Optional (amount_sat, sender, comment), e.g. (2100, "CHESTER", "GM")
ZAP_MINI_BOLT_ICON = (
    "......Y.",
    ".....YY.",
    "....YY..",
    "...YWY..",
    "..YWY...",
    ".YYYYYYY",
    "YYYYYYY.",
    "...YYY..",
    "..YYY...",
    "..YY....",
    ".YY.....",
    ".Y......",
)

STATS_PROGRESS_BAR_TICKS = False  # Set True to show 25%/50%/75% tick marks inside progress bars

STATS_COLORS = (
    0xFFFFFF,  # 1: white
    0xFF7A00,  # 2: Bitcoin orange
    0x00E676,  # 3: green
    0xFF3030,  # 4: red
    0xFFD000,  # 5: amber
    0x38B6FF,  # 6: cyan
    0x666666,  # 7: dim gray
    0x2563FF,  # 8: US flag blue
    0xA855F7,  # 9: Nostr purple
    0x0A6E28,  # 10: pine green (Christmas tree shading)
    0x8A4A14,  # 11: bark brown (Christmas tree trunk, reindeer)
    0xFFB48C,  # 12: skin (Santa)
    0x7A0A0A,  # 13: dark red (Santa hat shading)
)
STATS_WHITE = 1
STATS_ORANGE = 2
STATS_GREEN = 3
STATS_RED = 4
STATS_AMBER = 5
STATS_CYAN = 6
STATS_DIM = 7
STATS_BLUE = 8
STATS_PURPLE = 9
STATS_PINE = 10
STATS_BROWN = 11
STATS_SKIN = 12
STATS_DARK_RED = 13

# ------------------------- Christmas Season Theme -----------------------------
XMAS_ENABLED = True
XMAS_SEASON_START = (12, 1)        # (month, day) first day of the season, inclusive
XMAS_SEASON_END = (12, 26)         # (month, day) last day of the season, inclusive
XMAS_SHOW_FOR = 20                 # Seconds the Christmas screen stays on screen
XMAS_FRAME_INTERVAL = 0.08         # Seconds between animation frames
XMAS_SNOWFLAKES = 18               # Falling flakes on the Christmas screen
XMAS_SNOW_PILE_MAX = 4             # Max rows of settled snow on the Christmas screen
XMAS_SLEIGH_ENABLED = True         # Santa's sleigh flies across the top once per showing
XMAS_SLEIGH_DELAY = 2.5            # Seconds into the showing before the sleigh appears
XMAS_SLEIGH_SPEED = 12.0           # Sleigh speed in pixels per second
XMAS_DASHBOARD_SNOW = True         # Light snowfall over the main price dashboard in season
XMAS_DASHBOARD_SNOWFLAKES = 7      # Falling flakes over the dashboard
XMAS_DASHBOARD_SNOW_COLOR = 0xCFE3FF
XMAS_GREETING_FOOTER = "STACK SATS"  # Third line under MERRY CHRISTMAS on Dec 25+
XMAS_PREVIEW_DATE = None           # Optional (month, day) to force the theme on, e.g. (12, 24)
XMAS_SEASON_CHECK_INTERVAL = 60    # Seconds between calendar checks
XMAS_WOBBLE = (0, 0, 1, 1, 0, 0, -1, -1)  # Horizontal sway pattern for falling flakes
XMAS_LIGHT_COLORS = (STATS_RED, STATS_AMBER, STATS_CYAN, STATS_PURPLE, STATS_BLUE, STATS_WHITE)
XMAS_ART_COLORS = {
    "W": STATS_WHITE,
    "G": STATS_GREEN,
    "P": STATS_PINE,
    "R": STATS_RED,
    "Y": STATS_AMBER,
    "O": STATS_ORANGE,
    "N": STATS_BROWN,
    "D": STATS_DIM,
    "B": STATS_BLUE,
    "U": STATS_PURPLE,
    "C": STATS_CYAN,
    "S": STATS_SKIN,
    "K": STATS_DARK_RED,
}
XMAS_TREE_X = 1
XMAS_TREE_Y = 11
XMAS_TREE_ART = (
    "........G........",
    ".......GGG.......",
    "......GGGGG......",
    ".....GGGGGGG.....",
    "....PGGGGGGGP....",
    "......GGGGG......",
    ".....GGGGGGG.....",
    "....GGGGGGGGG....",
    "...GGGGGGGGGGG...",
    "..PGGGGGGGGGGGP..",
    ".....GGGGGGG.....",
    "....GGGGGGGGG....",
    "...GGGGGGGGGGG...",
    "..GGGGGGGGGGGGG..",
    ".GGGGGGGGGGGGGGG.",
    "PPGGGGGGGGGGGGGPP",
    ".......NNN.......",
    ".......NNN.......",
)
XMAS_STAR_ART = (
    "..Y..",
    "YYYYY",
    ".YYY.",
    ".Y.Y.",
)
XMAS_STAR_CENTER = (8, -3)         # Star center pixel relative to the tree origin
# Twinkling tree lights, (x, y) relative to the tree origin
XMAS_LIGHTS = (
    (7, 2), (9, 4), (6, 4),
    (8, 6), (5, 8), (11, 7), (9, 9),
    (6, 11), (10, 12), (4, 13), (13, 13), (8, 14), (3, 15), (12, 15),
)
XMAS_SLEIGH_Y = 0
# Two gallop frames, sleigh on the left and reindeer leading to the right
XMAS_SLEIGH_FRAMES = (
    (
        "...W..................N.N...N.N.",
        "..RRR..................N.....N..",
        "..RWR...........D....NNNN..NNNNR",
        "RRRRRRR...DDDDDD.DDDNNNN.DNNNN..",
        ".RRRRR..............N..N...N..N.",
        "YYYYYYY.........................",
    ),
    (
        "...W..................N.N...N.N.",
        "..RRR..................N.....N..",
        "..RWR...........D....NNNN..NNNNR",
        "RRRRRRR...DDDDDD.DDDNNNN.DNNNN..",
        ".RRRRR...............NN.....NN..",
        "YYYYYYY.........................",
    ),
)
XMAS_SLEIGH_WIDTH = 32
# Wrapped presents: (art, x, y) drawn in front of the tree base
XMAS_PRESENT_RED = (
    ".Y.Y.",
    "RRYRR",
    "YYYYY",
    "RRYRR",
)
XMAS_PRESENT_BLUE = (
    ".WW.",
    "BWBB",
    "WWWW",
    "BWBB",
)
XMAS_PRESENT_PURPLE = (
    "UGU",
    "GGG",
    "UGU",
)
XMAS_PRESENTS = (
    (XMAS_PRESENT_RED, 1, 26),
    (XMAS_PRESENT_BLUE, 12, 26),
    (XMAS_PRESENT_PURPLE, 16, 27),
)

# ------------------------- Christmas Cut Scenes -------------------------------
# Short full-screen animations when the dashboard hands off to the screen
# rotation and when the rotation returns to the dashboard (season only).
XMAS_CUTSCENES_ENABLED = True
XMAS_CUTSCENE_DURATION = 8.0       # Seconds per cut scene
XMAS_CUTSCENE_FRAME_INTERVAL = 0.05  # Seconds between cut scene frames (20 fps target)
XMAS_HOLD_FETCHES_IN_CUTSCENE = True  # Wait to fetch data until a cut scene ends, so it never freezes
XMAS_LOG_FPS = True               # Log the frame rate of each cut scene on the serial console
XMAS_GC_BEFORE_CUTSCENE = True    # Collect garbage as a cut scene starts, so it does not pause mid-scene
XMAS_USE_SPRITES = True           # Draw cut scene art, text and still parts from cached bitmaps (much faster)
XMAS_MODE_CHECK_INTERVAL = 0.5    # Seconds between screen-schedule checks on the Christmas screen
XMAS_CUTSCENE_MODE = "xmas cutscene"
XMAS_CUTSCENE_EVERY_SCREEN = True  # True: between every screen; False: only around the dashboard
# Played in turn, so consecutive cut scenes always differ
XMAS_CUTSCENES = (
    "sleigh", "fireplace", "skiing", "cocoa", "presents", "snowman", "aurora", "skating",
    "santa", "gingerbread", "bells", "lights", "snowballs", "cookies", "bitcoin", "blizzard",
)
XMAS_STOCKING_ART = (
    "WWWW..",
    "WWWW..",
    ".RRR..",
    ".RRR..",
    ".RRR..",
    ".RRRRR",
    ".RRRRR",
    "..RRR.",
)
XMAS_SMALL_TREE_ART = (
    "..G..",
    ".GGG.",
    "..G..",
    ".GGG.",
    "GGGGG",
    "..N..",
)
XMAS_SKIER_ART = (
    "...R...",
    "..RRR..",
    "..SSS.D",
    ".UUUUD.",
    "UUUUUD.",
    "..UU...",
    "..BBB..",
    "YYYYYYY",
)
XMAS_SKATER_ART = (
    ".RR..",
    ".SS..",
    "RUUUU",
    ".UU..",
    ".UU..",
    ".B.B.",
    ".B..B",
    "WW.WW",
)
XMAS_GINGERBREAD_FRAMES = (
    (
        "....OOO....",
        "...OOOOO...",
        "...O.O.O...",
        "...OOOOO...",
        "...OWWWO...",
        "....OOO....",
        "OOOOOOOOOOO",
        "W.OOOROOO.W",
        "...OOOOO...",
        "...OOGOO...",
        "...OOOOO...",
        "...OO.OO...",
        "..OO...OO..",
        "..OW...WO..",
    ),
    (
        "....OOO....",
        "...OOOOO...",
        "...O.O.O...",
        "...OOOOO...",
        "...OWWWO...",
        "W...OOO...W",
        "OO.OOOOO.OO",
        ".OOOOROOOO.",
        "...OOOOO...",
        "...OOGOO...",
        "...OOOOO...",
        "....O.O....",
        "....O.O....",
        "...OW.WO...",
    ),
)
XMAS_BELL_ART = (
    "....YYY....",
    "...YYWYY...",
    "..YYWYYYY..",
    "..YWYYYYY..",
    "..YYYYYYY..",
    ".YYYYYYYYY.",
    ".YYYYYYYYY.",
    "YYYYYYYYYYY",
    "OOOOOOOOOOO",
)
XMAS_BOW_ART = (
    "RR...RR",
    "RRRRRRR",
    "RR.R.RR",
    "..R.R..",
    ".R...R.",
)
XMAS_CABIN_ART = (
    "..........DD........",
    "......WWWWDDWW......",
    ".....WWWWWDDWWW.....",
    "....WWWWWWWWWWWW....",
    "...WWWWWWWWWWWWWW...",
    "..WWWWWWWWWWWWWWWW..",
    ".WWWWWWWWWWWWWWWWWW.",
    "..NNNNNNNNNNNNNNNN..",
    "..NNYYYNNNNNNYYYNN..",
    "..NNYYYNNDDNNYYYNN..",
    "..NNYYYNNDDNNYYYNN..",
    "..NNNNNNNDDNNNNNNN..",
    "..NNNNNNNDDNNNNNNN..",
)
XMAS_PINE_ART = (
    "...P...",
    "..PPP..",
    ".PPPPP.",
    "..PPP..",
    ".PPPPP.",
    "PPPPPPP",
    "..PPP..",
    ".PPPPP.",
    "PPPPPPP",
    "...N...",
)
XMAS_KID_ART = (
    ".RRR.",
    "RRRRR",
    ".SSS.",
    ".S.S.",
    ".SSS.",
)
XMAS_TOP_HAT_ART = (
    "..DDD..",
    "..DDD..",
    "..RRR..",
    "DDDDDDD",
)
XMAS_BITCOIN_ART = (
    ".W.W..",
    "WWWWW.",
    ".W..WW",
    ".WWWW.",
    ".W..WW",
    ".W..WW",
    "WWWWW.",
    ".W.W..",
)
XMAS_SNOWFLAKE_ART = (
    "W.W.W",
    ".WWW.",
    "WWWWW",
    ".WWW.",
    "W.W.W",
)
XMAS_LIGHT_BULB_COLORS = (STATS_RED, STATS_AMBER, STATS_GREEN, STATS_BLUE, STATS_PURPLE)
XMAS_KID_BLUE_ART = tuple(row.replace("R", "B") for row in XMAS_KID_ART)
XMAS_LID_BOW_ART = ("YY..YY", "Y.YY.Y", ".YYYY.")
# Cut scenes whose still parts are drawn once into a cached background
XMAS_BACKGROUND_SCENES = (
    "sleigh", "fireplace", "skiing", "cocoa", "aurora", "skating",
    "gingerbread", "lights", "snowballs", "cookies",
)
XMAS_SANTA_ART = (
    "..........KRRRR.......",
    "........KRRRRRRRR.....",
    ".......KRRRRRRRRRRR...",
    "......KRRRRRRRRRRRRRWW",
    "......KRRRRRRRRRRRRRWW",
    ".....WWWWWWWWWWWWW....",
    ".....WWWWWWWWWWWWW....",
    "......SSSSSSSSSSS.....",
    "......SSS.SSS.SSS.....",
    "......SSSSSSSSSSS.....",
    ".....RSSSSSOSSSSSR....",
    "....WWWWWWSOSWWWWWW...",
    "....WWWWWWWWWWWWWWW...",
    "....WWWWWWWWWWWWWWW...",
    "....WWWWWWWWWWWWWWW...",
    ".....WWWWWWWWWWWWW....",
    "......WWWWWWWWWWW.....",
    ".......WWWWWWWWW......",
    ".........WWWWW........",
)
XMAS_SANTA_EYES = ((9, 8), (13, 8))  # Eye pixels (art coordinates), left then right
XMAS_SANTA_MOUTH = ((10, 13), (11, 13), (12, 13), (10, 14), (11, 14), (12, 14))
XMAS_SKY_STARS = ((4, 3), (13, 1), (22, 5), (31, 2), (40, 6), (47, 1), (58, 9), (36, 9), (9, 8))
XMAS_MOON_ART = (
    ".YYY.",
    "YYY..",
    "YY...",
    "YYY..",
    ".YYY.",
)
# Falling presents: (art, scale, x, landing bottom row, drop start seconds)
XMAS_PRESENT_DROPS = (
    (XMAS_PRESENT_BLUE, 2, 9, 31, 0.0),
    (XMAS_PRESENT_RED, 2, 18, 31, 0.25),
    (XMAS_PRESENT_PURPLE, 2, 29, 31, 0.5),
    (XMAS_PRESENT_BLUE, 2, 36, 31, 0.75),
    (XMAS_PRESENT_RED, 2, 45, 31, 1.0),
    (XMAS_PRESENT_PURPLE, 2, 13, 23, 1.3),
    (XMAS_PRESENT_RED, 2, 22, 23, 1.55),
    (XMAS_PRESENT_BLUE, 2, 39, 23, 1.8),
    (XMAS_PRESENT_PURPLE, 2, 27, 15, 2.05),
)
XMAS_PRESENTS_TEXT = "HAPPY HODLIDAYS"

# ------------------------- Bitcoin History ("On This Day") --------------------
# On matching historic Bitcoin dates, announces the milestone once per cycle for
# BTC_HISTORY_SHOW_FOR seconds with a custom pixel-art icon, date, and title.
# On all other days this screen is skipped automatically.
BTC_HISTORY_ENABLED = True
BTC_HISTORY_SHOW_FOR = 15         # Seconds the milestone stays on screen per cycle
BTC_HISTORY_PREVIEW_DATE = None   # Optional (month, day) override, e.g. (5, 22)

BTC_HISTORY_ICON_COLORS = {
    "W": STATS_WHITE,
    "O": STATS_ORANGE,
    "G": STATS_GREEN,
    "R": STATS_RED,
    "Y": STATS_AMBER,
    "C": STATS_CYAN,
    "D": STATS_DIM,
    "B": STATS_BLUE,
}

# 14x15 multi-color pixel-art icons rendered into the shared 64x32 stats bitmap.
BTC_HISTORY_ICONS = {
    "pizza": (
        "....OOOOOO....",
        "..OOOOOOOOOO..",
        ".OOYYYYYYYYOO.",
        ".OYRRYYYYYYYO.",
        "..YRRYYYYGYY..",
        "..YYYYYYRRYY..",
        "...YYYYYRRY...",
        "...YYYYYYYY...",
        "....YYRRYY....",
        "....YYRRYY....",
        ".....YYYY.....",
        ".....YYYY.....",
        "......YY......",
        "......YY......",
        ".......Y......",
    ),
    "block": (
        "......YY......",
        "....YYYYYY....",
        "..YYYYWWYYYY..",
        ".YYYYYYYYYYYY.",
        ".OOYYYYYYYYCC.",
        ".OOOOYYYYCCCC.",
        ".OOOOOOCCCCCC.",
        ".OOOOOOCCCCCC.",
        ".OOOOOOCCCCCC.",
        ".OOOOOOCCCCCC.",
        ".OOOOOOCCCCCC.",
        "..OOOOOCCCCC..",
        "....OOOCCC....",
        "......OC......",
        "..............",
    ),
    "paper": (
        ".WWWWWWWWW....",
        ".WWWWWWWWWW...",
        ".WOOOOOOWWDW..",
        ".WWWWWWWWDDDW.",
        ".WDDDDDDWWWWW.",
        ".WWWWWWWWWWWW.",
        ".WDDDDDDDDDDW.",
        ".WWWWWWWWWWWW.",
        ".WDDDDDDDDDDW.",
        ".WWWWWWWWWWWW.",
        ".WDDDDDWWDDWW.",
        ".WWWWWWWWWWWW.",
        ".WDDDDDDDDDDW.",
        ".WWWWWWWWWWWW.",
        "..............",
    ),
    "coin": (
        "....OOOOOO....",
        "..OOYYYYYYOO..",
        ".OYYYWYYWYYYO.",
        ".OYWWWWWWWYYO.",
        "OYYYWYYYYWWYYO",
        "OYYYWYYYYWWYYO",
        "OYYYWWWWWWYYYO",
        "OYYYWYYYYWWYYO",
        "OYYYWYYYYWWYYO",
        ".OYWWWWWWWYYO.",
        ".OYYYWYYWYYYO.",
        "..OOYYYYYYOO..",
        "....OOOOOO....",
        "..............",
        "..............",
    ),
    "bolt": (
        ".........Y....",
        "........YY....",
        ".......YYY....",
        "......YYY.....",
        ".....YWYY.....",
        "....YWYY......",
        "...YYYYYYYYY..",
        "..YYYYYYYYY...",
        "......YYYY....",
        ".....YYYY.....",
        ".....YYY......",
        "....YYY.......",
        "....YY........",
        "....Y.........",
        "..............",
    ),
    "halving": (
        ".WWWWWWWWWWWW.",
        ".WOOOOOOOOOOW.",
        "..WYYYYYYYYW..",
        "...WYYYYYYW...",
        "....WYYYYW....",
        ".....WYYW.....",
        "......WW......",
        ".....WYYW.....",
        "....W.YY.W....",
        "...W..YY..W...",
        "..W..YYYY..W..",
        ".W.YYYYYYYY.W.",
        ".WOOOOOOOOOOW.",
        ".WWWWWWWWWWWW.",
        "..............",
    ),
    "chart": (
        "..........GGGG",
        "...........GGG",
        "..........GGGG",
        ".........GG..G",
        "D.......GG....",
        "D......GG.....",
        "D..GG.GG......",
        "D.GGGGGG......",
        "DGG..GG.......",
        "DG............",
        "D.............",
        "D.............",
        "DDDDDDDDDDDDDD",
        "..............",
        "..............",
    ),
    "rocket": (
        "......RR......",
        ".....RRRR.....",
        "....RRRRRR....",
        "....WWWWWW....",
        "...WWWCCWWW...",
        "...WWWCCWWW...",
        "...WWWWWWWW...",
        "..RWWWWWWWWR..",
        ".RRWWWWWWWWRR.",
        ".RRWWWWWWWWRR.",
        ".R..DDDDDD..R.",
        "....OYYYYO....",
        ".....OYYO.....",
        "......OO......",
        "......YY......",
    ),
    "sneaker": (
        "..............",
        "..............",
        "..............",
        "..............",
        ".OO....O......",
        ".OO...OOW.....",
        ".OOOOOOOO.....",
        ".OOWWOOOOW....",
        ".OOOOOOOOOOO..",
        ".OOOOOOOOOOOOO",
        ".WWWWWWWWWWWWW",
        "..WWWWWWWWWWW.",
        "..............",
        "..............",
        "..............",
    ),
    "diamond_hands": (
        ".W............",
        "WWW.CCCCCC....",
        ".W.CCWWCCCC...",
        "..CCWWWWCCWC..",
        "...CCWCCCCC...",
        "....CCWCCC..W.",
        ".....CCCC.....",
        ".Y.Y..CC..Y.Y.",
        ".YOY......YOY.",
        "YYOY.Y..Y.YOYY",
        ".OYOYY..YYOYO.",
        "..OYYY..YYYO..",
        "..OYYO..OYYO..",
        "..OOO....OOO..",
        "..DDD....DDD..",
    ),
    "sprout": (
        ".GGGG.........",
        "GGGGGG...GGG..",
        ".GGGGGG.GGGG..",
        "....GGGGGG....",
        "......GG......",
        ".DDDDDOODDDDD.",
        ".....OOOO.....",
        "....OOOOOO....",
        "...O.OOOO.....",
        "..O..OOOOO....",
        ".....OOOO.O...",
        ".....OOO...O..",
        "....O.OO......",
        "......OO......",
        "......O.......",
    ),
    "cake": (
        "......Y.......",
        ".....YYY......",
        ".....OYO......",
        "......C.......",
        "....WWWWW.....",
        "..WWWWWWWWW...",
        ".WWRWWWWWCWW..",
        ".WWWWWWWRWWW..",
        "..OOOOOOOOO...",
        "..OYOYOYOYO...",
        "...OYOYOYO....",
        "...OYOYOYO....",
        "....OOOOO.....",
        "..............",
        "..............",
    ),
    "shield": (
        "..............",
        "....WWWWWW....",
        "..WWCCCCCCWW..",
        ".WWCCCCCCCCWW.",
        ".WCCCCCCCCCCW.",
        ".WCCCCCCCYCCW.",
        ".WCCCCCCYYCCW.",
        ".WCCYCCYYCCCW.",
        ".WCCYYYYCCCCW.",
        "..WCCYYCCCCW..",
        "..WCCCCCCCCW..",
        "...WCCCCCCW...",
        "....WWCCWW....",
        ".....WWWW.....",
        "......WW......",
    ),
    "faucet": (
        "..............",
        "..WWWWWW......",
        "....DD........",
        "...WWWW.......",
        "WWWWWWWWWW....",
        "WWWWWWWWWWW...",
        "DDDDDDDDWWW...",
        "........DWW...",
        "..............",
        ".........O....",
        "........OYO...",
        ".......OWYYO..",
        ".......OYYYO..",
        "........OOO...",
        "..............",
    ),
    "dollar": (
        "......GG......",
        "......GG......",
        "...GGGGGGGG...",
        "..GWWGGGGGGG..",
        "..GW..GG..GG..",
        "..GG..GG......",
        "...GGGGGGG....",
        "....GGGGGGG...",
        "......GG..GG..",
        "..GG..GG..GG..",
        "..GGGGGGGGGG..",
        "...GGGGGGGG...",
        "......GG......",
        "......GG......",
        "..............",
    ),
}

# (month, day) -> (date_label, year_str, title_line1, title_line2, detail, icon)
BTC_HISTORY_EVENTS = {
    (1, 3):   ("JAN 3",  "2009", "GENESIS",   "BLOCK 0",     "50 BTC",      "block"),
    (1, 10):  ("JAN 10", "2009", "RUNNING",   "BITCOIN",     "HAL FINNEY",  "sneaker"),
    (1, 11):  ("JAN 11", "2024", "SPOT ETF",  "NOW TRADING", "11 US ETFS",  "chart"),
    (1, 12):  ("JAN 12", "2009", "FIRST TX",  "10 BTC",      "SAT TO HAL",  "coin"),
    (2, 9):   ("FEB 9",  "2011", "BITCOIN",   "HITS $1",     "USD PARITY",  "dollar"),
    (3, 15):  ("MAR 15", "2018", "LIGHTNING", "MAINNET",     "LND BETA",    "bolt"),
    (4, 5):   ("APR 5",  "1975", "SATOSHI",   "NAKAMOTO",    "BIRTHDAY",    "cake"),
    (4, 20):  ("APR 20", "2024", "HALVING 4", "3.125 BTC",   "BLK 840K",    "halving"),
    (5, 11):  ("MAY 11", "2020", "HALVING 3", "6.25 BTC",    "BLK 630K",    "halving"),
    (5, 22):  ("MAY 22", "2010", "BITCOIN",   "PIZZA DAY",   "10,000 BTC",  "pizza"),
    (6, 11):  ("JUN 11", "2010", "BITCOIN",   "FAUCET",      "5 BTC FREE",  "faucet"),
    (7, 9):   ("JUL 9",  "2016", "HALVING 2", "12.5 BTC",    "BLK 420K",    "halving"),
    (8, 1):   ("AUG 1",  "2017", "UASF DAY",  "SEGWIT",      "BIP 148",     "shield"),
    (10, 31): ("OCT 31", "2008", "BITCOIN",   "WHITEPAPER",  "SATOSHI",     "paper"),
    (11, 14): ("NOV 14", "2021", "TAPROOT",   "UPGRADE",     "BLK 709632",  "sprout"),
    (11, 28): ("NOV 28", "2012", "HALVING 1", "25 BTC",      "BLK 210K",    "halving"),
    (12, 4):  ("DEC 4",  "2024", "BITCOIN",   "HITS $100K",  "MILESTONE",   "rocket"),
    (12, 18): ("DEC 18", "2013", "HODL DAY",  "I AM HODLING", "BITCOINTALK", "diamond_hands"),
}

# ------------------------- Fear & Greed Gauge ---------------------------------
# Set FEAR_GREED_ENABLED = True to rotate a Fear & Greed index gauge onto the
# display alongside the dashboard. Uses CoinMarketCap ("cmc") by default with
# automatic fallback to Alternative.me ("alternative").
FEAR_GREED_ENABLED = True
FEAR_GREED_PHOTO_MODE = False
FEAR_GREED_SHOW_EVERY = 180  # Seconds from one gauge appearance to the next
FEAR_GREED_SHOW_FOR = 20  # Seconds the gauge stays on screen each time
FEAR_GREED_REFRESH_INTERVAL = 900  # Refresh every 15 min (CMC updates intraday)
FEAR_GREED_SOURCE = "cmc"  # Primary feed: "cmc" (CoinMarketCap) or "alternative"
FEAR_GREED_FALLBACK_ENABLED = True  # Try secondary feed if primary fails
FEAR_GREED_CMC_API_URL = (
    "https://api.coinmarketcap.com/data-api/v3/fear-greed/chart"
)
FEAR_GREED_CMC_WINDOW_SECONDS = 172800  # 48h query window for CMC chart endpoint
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
last_night_dim_check = None
last_mempool_fetch = None
last_difficulty_fetch = None
current_time_display = "0000"  # Initialize with a default value
active_dim_level = GLOBAL_DIM_LEVEL

last_displayed_btc_price = None
last_displayed_block_height = None
last_displayed_moscow_time = None
ticker_message = None
fear_greed_value = None
last_fear_greed_fetch = None
fear_greed_visible = False
mempool_fees = None
difficulty_data = None
hashrate_data = None
last_hashrate_fetch = None
lightning_data = None
last_lightning_fetch = None
btc_ath_usd = ATH_FLOOR_USD
last_ath_fetch = None
ath_celebration_price = None
ath_celebration_started = None
ath_last_interrupt_price = None
ath_last_interrupt_time = None
ath_pending_interrupt = False
us_debt_data = None
last_us_debt_fetch = None
gold_data = None
last_gold_fetch = None
btc_historical_prices = None
last_btc_history_price_fetch = None
btc_gold_history_cycle_idx = 0
obituary_total = None
obituary_year_counts = None
obituary_pool = []
obituary_active = None
obituary_shown_count = 0
last_obituary_fetch = None
obituary_ticker_last_x = None
zap_owner_npub = ""
zap_stats_data = None
zap_last_received = None
last_zap_fetch = None
zap_seen_ids = []
zap_seen_initialized = False
zap_pending_alerts = []
zap_active_alert = None
network_stats_visible = False
network_stats_render_key = None
network_stats_bitmap = None
network_stats_palette = None
network_stats_grid = None
xmas_in_season = False
xmas_last_season_check = None
xmas_scene = None              # bytearray copy of the static Christmas scene (64x32 color indices)
xmas_pile = None               # bytearray of settled-snow height per column
xmas_flakes = None             # list of [x, y, speed, sway_phase, color]
xmas_dynamic_pixels = []       # (x, y) pixels drawn last frame, restored from xmas_scene
xmas_last_frame = None
xmas_snow_bitmap = None        # transparent dashboard snow overlay
xmas_snow_palette = None
xmas_snow_grid = None
xmas_dash_flakes = None        # list of [x, y, speed, sway_phase, drawn_x, drawn_y]
xmas_dash_last_frame = None
xmas_cutscene_index = 0        # Next entry of XMAS_CUTSCENES to play
xmas_cutscene_kind = None      # Cut scene playing now
xmas_cutscene_next = None      # Screen to show after the cut scene
xmas_cutscene_started_ns = None  # Cut scene start on the nanosecond animation clock
xmas_screen_started_ns = None    # Christmas screen start on the nanosecond animation clock
xmas_refresh_held = False        # True while auto-refresh is off for whole-frame updates
xmas_cutscene_stats = None       # [frames, draw ns, draw max, longest gap, push ns, push max, gc ns]
xmas_loop_prof = None            # Main-loop ns per section while a cut scene plays, then loop count
xmas_prof_last_ns = None
xmas_mode_checked_at = None      # Last full screen-schedule check while a Christmas animation runs
xmas_sprite_cache = {}           # Cached art, circle and text bitmaps for bitmaptools.blit
xmas_background_cache = {}       # Cut scene kind -> cached bitmap of its still parts
xmas_cutscene_seeds = None     # list of [x, y, speed, sway_phase] for cut-scene snow
xmas_cutscene_last_frame = None
display_mode = "dashboard"
display_mode_started = time.monotonic()
last_ticker_finished = None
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
# Optional 24h price history backfill endpoint.
# Set CHART_HISTORY_URL in settings.toml (or chartHistoryUrl in device_keys.json)
# to override locally, or leave unset to accept api_chart_history_url from cloud settings.
local_chart_history_url = (os.getenv("CHART_HISTORY_URL") or "").strip()
api_chart_history_url = local_chart_history_url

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

# Turn the picture upside down for a panel mounted the other way up (USB cable
# exiting the other side). Set DISPLAY_ROTATION = 180 in settings.toml.
# Only 0 and 180 keep the 64x32 layout; any other value is ignored.
DISPLAY_ROTATION = 0
try:
    _rotation_setting = os.getenv("DISPLAY_ROTATION")
    if _rotation_setting is not None and str(_rotation_setting).strip() != "":
        DISPLAY_ROTATION = 180 if int(_rotation_setting) == 180 else 0
except (TypeError, ValueError):
    DISPLAY_ROTATION = 0
if DISPLAY_ROTATION:
    try:
        matrixportal.display.rotation = DISPLAY_ROTATION
    except Exception as e:
        print("Display rotation failed:", e)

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

# ------------------------- Nostr npub Configuration ---------------------------
def _is_valid_npub(npub):
    """Return True if npub is a syntactically valid 63-char Bech32 npub1 string."""
    if not isinstance(npub, str):
        return False
    candidate = npub.strip().lower()
    if len(candidate) != 63 or not candidate.startswith("npub1"):
        return False
    for ch in candidate[5:]:
        if ch not in ZAP_BECH32_CHARSET:
            return False
    return True


def _reset_zap_state():
    """Clear cached zap stats, dedupe history, and alerts (e.g. when npub changes)."""
    global zap_stats_data, zap_last_received, last_zap_fetch
    global zap_seen_initialized, zap_active_alert, network_stats_render_key
    zap_stats_data = None
    zap_last_received = None
    last_zap_fetch = None
    zap_seen_ids.clear()
    zap_seen_initialized = False
    zap_pending_alerts.clear()
    zap_active_alert = None
    if display_mode in ("zap stats", "zap alert"):
        network_stats_render_key = None


def _set_zap_owner_npub(candidate):
    """Validate and apply a new owner npub; returns True when accepted."""
    global zap_owner_npub
    if not _is_valid_npub(candidate):
        return False
    normalized = candidate.strip().lower()
    if normalized != zap_owner_npub:
        zap_owner_npub = normalized
        _reset_zap_state()
        timed_print("Zap feed configured for npub ending", normalized[-8:])
    return True


def load_zap_owner_npub():
    """Load owner npub from settings.toml ZAP_OWNER_NPUB, falling back to ZAP_OWNER_NPUB."""
    global zap_owner_npub
    env_npub = ""
    try:
        raw_env = os.getenv("ZAP_OWNER_NPUB", "")
        if isinstance(raw_env, str):
            env_npub = raw_env.strip()
    except Exception:
        env_npub = ""
    raw_npub = env_npub if env_npub else ZAP_OWNER_NPUB
    if not raw_npub:
        zap_owner_npub = ""
        return False
    if _set_zap_owner_npub(raw_npub):
        return True
    timed_print("ZAP_OWNER_NPUB is malformed; zap counter disabled")
    zap_owner_npub = ""
    return False


# ------------------------- Import Cloud Settings -----------------------------------
def load_device_keys():
    global device_id, device_api_key, settings_url
    global local_chart_history_url, api_chart_history_url
    try:
        with open(DEVICE_KEYS_FILE, "r") as f:
            data = json.load(f)
            device_id = data.get("deviceId", device_id)
            device_api_key = data.get("apiKey", device_api_key)
            if not local_chart_history_url:
                key_chart_url = data.get(
                    "chartHistoryUrl", data.get("api_chart_history_url", "")
                )
                if isinstance(key_chart_url, str) and key_chart_url.strip():
                    local_chart_history_url = key_chart_url.strip()
                    api_chart_history_url = local_chart_history_url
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
    global NIGHT_DIM_ENABLED
    global NIGHT_DIM_START_HOUR
    global NIGHT_DIM_END_HOUR
    global NIGHT_DIM_LEVEL
    global BTC_HISTORY_ENABLED
    global US_DEBT_ENABLED
    global BTC_GOLD_ENABLED
    global BTC_PRICE_HISTORY_ENABLED
    global BTC_GOLD_HISTORY_ENABLED
    global SUPPLY_ENABLED
    global SATS_USD_ENABLED
    global OBITUARY_ENABLED
    global OBITUARY_QUOTE_TICKER_ENABLED
    global ZAP_ENABLED
    global ZAP_ALERT_ENABLED
    global ZAP_STATS_RANGE
    global last_zap_fetch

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
            if local_chart_history_url:
                api_chart_history_url = local_chart_history_url
            elif isinstance(chart_history_url, str):
                api_chart_history_url = chart_history_url.strip()
            night_dim_enabled = settings_json.get(
                "conf_display_night_dim_enabled", NIGHT_DIM_ENABLED
            )
            if isinstance(night_dim_enabled, bool):
                NIGHT_DIM_ENABLED = night_dim_enabled
            night_dim_start = settings_json.get("conf_display_night_dim_start_hour")
            if (
                isinstance(night_dim_start, int)
                and not isinstance(night_dim_start, bool)
                and 0 <= night_dim_start <= 23
            ):
                NIGHT_DIM_START_HOUR = night_dim_start
            night_dim_end = settings_json.get("conf_display_night_dim_end_hour")
            if (
                isinstance(night_dim_end, int)
                and not isinstance(night_dim_end, bool)
                and 0 <= night_dim_end <= 23
            ):
                NIGHT_DIM_END_HOUR = night_dim_end
            night_dim_level = settings_json.get("conf_display_night_dim_level")
            if (
                isinstance(night_dim_level, int)
                and not isinstance(night_dim_level, bool)
                and 1 <= night_dim_level <= 10
            ):
                NIGHT_DIM_LEVEL = night_dim_level
            btc_history_enabled = settings_json.get(
                "conf_display_btc_history_enabled", BTC_HISTORY_ENABLED
            )
            if isinstance(btc_history_enabled, bool):
                BTC_HISTORY_ENABLED = btc_history_enabled

            us_debt_enabled = settings_json.get(
                "conf_display_us_debt_enabled", US_DEBT_ENABLED
            )
            if isinstance(us_debt_enabled, bool):
                US_DEBT_ENABLED = us_debt_enabled

            btc_gold_enabled = settings_json.get(
                "conf_display_btc_gold_enabled", BTC_GOLD_ENABLED
            )
            if isinstance(btc_gold_enabled, bool):
                BTC_GOLD_ENABLED = btc_gold_enabled

            btc_price_history_enabled = settings_json.get(
                "conf_display_btc_price_history_enabled", BTC_PRICE_HISTORY_ENABLED
            )
            if isinstance(btc_price_history_enabled, bool):
                BTC_PRICE_HISTORY_ENABLED = btc_price_history_enabled

            btc_gold_history_enabled = settings_json.get(
                "conf_display_btc_gold_history_enabled", BTC_GOLD_HISTORY_ENABLED
            )
            if isinstance(btc_gold_history_enabled, bool):
                BTC_GOLD_HISTORY_ENABLED = btc_gold_history_enabled

            supply_enabled = settings_json.get(
                "conf_display_supply_enabled", SUPPLY_ENABLED
            )
            if isinstance(supply_enabled, bool):
                SUPPLY_ENABLED = supply_enabled

            sats_usd_enabled = settings_json.get(
                "conf_display_sats_usd_enabled", SATS_USD_ENABLED
            )
            if isinstance(sats_usd_enabled, bool):
                SATS_USD_ENABLED = sats_usd_enabled

            obituary_enabled = settings_json.get(
                "conf_display_obituary_enabled", OBITUARY_ENABLED
            )
            if isinstance(obituary_enabled, bool):
                OBITUARY_ENABLED = obituary_enabled

            obituary_quote_ticker_enabled = settings_json.get(
                "conf_display_obituary_quote_ticker_enabled",
                OBITUARY_QUOTE_TICKER_ENABLED,
            )
            if isinstance(obituary_quote_ticker_enabled, bool):
                OBITUARY_QUOTE_TICKER_ENABLED = obituary_quote_ticker_enabled

            zap_enabled = settings_json.get("conf_display_zap_enabled", ZAP_ENABLED)
            if isinstance(zap_enabled, bool):
                ZAP_ENABLED = zap_enabled
            zap_alert_enabled = settings_json.get(
                "conf_display_zap_alert_enabled", ZAP_ALERT_ENABLED
            )
            if isinstance(zap_alert_enabled, bool):
                ZAP_ALERT_ENABLED = zap_alert_enabled
            zap_range = settings_json.get("conf_zap_stats_range")
            if isinstance(zap_range, str):
                zap_range_norm = zap_range.strip().lower()
                if zap_range_norm in ZAP_VALID_RANGES and zap_range_norm != ZAP_STATS_RANGE:
                    ZAP_STATS_RANGE = zap_range_norm
                    last_zap_fetch = None
            cloud_npub = settings_json.get("conf_zap_owner_npub")
            if isinstance(cloud_npub, str) and cloud_npub.strip():
                _set_zap_owner_npub(cloud_npub)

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


# Load device keys, owner npub, and fetch initial cloud settings
load_device_keys()
load_zap_owner_npub()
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
    fear_greed_palette[GAUGE_WHITE_INDEX] = dim_color(0xFFFFFF, active_dim_level)
    _build_fear_greed_arc()
    fear_greed_grid = displayio.TileGrid(
        fear_greed_bitmap, pixel_shader=fear_greed_palette
    )
    fear_greed_grid.hidden = True
    matrixportal.display.root_group.append(fear_greed_grid)
    gc.collect()


def _update_price_chart_palette(level):
    if price_chart_palette is None:
        return
    price_chart_palette[0] = 0x000000
    price_chart_palette[1] = dim_color(PRICE_CHART_LINE_COLOR, level)
    price_chart_palette[2] = dim_color(PRICE_CHART_UP_COLOR, level)
    price_chart_palette[3] = dim_color(PRICE_CHART_DOWN_COLOR, level)
    price_chart_palette[4] = dim_color(0xFFFFFF, level)
    subdued = max(1, round(level * 0.4))
    for chart_color_index, chart_color in enumerate(
        (PRICE_CHART_LINE_COLOR, PRICE_CHART_UP_COLOR, PRICE_CHART_DOWN_COLOR)
    ):
        price_chart_palette[5 + chart_color_index] = dim_color(chart_color, subdued)
    price_chart_palette[PRICE_CHART_LOADING_COLOR_INDEX] = dim_color(0xFFFFFF, subdued)


def _update_network_stats_palette(level):
    if network_stats_palette is None:
        return
    network_stats_palette[0] = 0x000000
    for idx, color in enumerate(STATS_COLORS, start=1):
        dimmed = dim_color(color, level)
        if idx == STATS_DIM and (dimmed & 0xF0F0F0) == 0:
            # Keep >= 0x10 per channel so borders and labels stay lit on bit_depth=4 matrices
            dimmed = 0x181818
        network_stats_palette[idx] = dimmed


def setup_network_stats_display():
    global network_stats_bitmap, network_stats_palette, network_stats_grid
    network_stats_bitmap = displayio.Bitmap(64, 32, len(STATS_COLORS) + 1)
    network_stats_palette = displayio.Palette(len(STATS_COLORS) + 1)
    _update_network_stats_palette(active_dim_level)
    network_stats_grid = displayio.TileGrid(
        network_stats_bitmap, pixel_shader=network_stats_palette
    )
    network_stats_grid.hidden = True
    matrixportal.display.root_group.append(network_stats_grid)
    gc.collect()


def _update_xmas_snow_palette(level):
    if xmas_snow_palette is None:
        return
    xmas_snow_palette[1] = dim_color(XMAS_DASHBOARD_SNOW_COLOR, level)


def setup_xmas_snow_overlay():
    """Add a transparent 64x32 layer on top of everything for dashboard snowfall."""
    global xmas_snow_bitmap, xmas_snow_palette, xmas_snow_grid
    xmas_snow_bitmap = displayio.Bitmap(64, 32, 2)
    xmas_snow_palette = displayio.Palette(2)
    xmas_snow_palette[0] = 0x000000
    xmas_snow_palette.make_transparent(0)
    _update_xmas_snow_palette(active_dim_level)
    xmas_snow_grid = displayio.TileGrid(xmas_snow_bitmap, pixel_shader=xmas_snow_palette)
    xmas_snow_grid.hidden = True
    matrixportal.display.root_group.append(xmas_snow_grid)
    gc.collect()


chart_loading_font = bitmap_font.load_font(FEAR_GREED_FONT)
chart_loading_font.load_glyphs("0123456789 +-.,/%~$ABCDEFGHIJKLMNOPQRSTUVWXYZ\"'!?:()#&;@_")
chart_header_font = bitmap_font.load_font("/fonts/5x8-lean.bdf")
chart_header_font.load_glyphs("0123456789+-.%$,!ABCDEFGHIJKLMNOPQRSTUVWXYZ")
big_number_font = bitmap_font.load_font("/fonts/Arial-Bold-12.bdf")
big_number_font.load_glyphs("0123456789.MK")
price_chart_bitmap = displayio.Bitmap(64, 32, 9)
price_chart_palette = displayio.Palette(9)
_update_price_chart_palette(active_dim_level)
price_chart_grid = displayio.TileGrid(
    price_chart_bitmap, pixel_shader=price_chart_palette
)
price_chart_grid.hidden = True
matrixportal.display.root_group.append(price_chart_grid)

if FEAR_GREED_ENABLED:
    setup_fear_greed_gauge()

if (
    HALVING_ENABLED
    or MEMPOOL_ENABLED
    or DIFFICULTY_ENABLED
    or BTC_HISTORY_ENABLED
    or BLOCK_1M_ENABLED
    or HASHRATE_ENABLED
    or LIGHTNING_ENABLED
    or ATH_ENABLED
    or US_DEBT_ENABLED
    or BTC_GOLD_ENABLED
    or BTC_PRICE_HISTORY_ENABLED
    or BTC_GOLD_HISTORY_ENABLED
    or SUPPLY_ENABLED
    or SATS_USD_ENABLED
    or OBITUARY_ENABLED
    or ZAP_ENABLED
    or XMAS_ENABLED
):
    setup_network_stats_display()

if XMAS_ENABLED and XMAS_DASHBOARD_SNOW:
    setup_xmas_snow_overlay()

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


def _format_fgi_title_label(value):
    """Return title-cased Fear & Greed classification matching the gauge zones."""
    zone_label = FEAR_GREED_ZONES[_fear_greed_zone_index(value)][1]
    return " ".join(
        word[0] + word[1:].lower() for word in zone_label.split() if word
    )


def _parse_displayed_price_float(value):
    """Parse last_displayed_btc_price (int/float/formatted string) into a positive float."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, str):
        cleaned = value.strip().replace("$", "").replace(",", "")
        if not cleaned:
            return None
        value = cleaned
    try:
        parsed = float(value)
    except (ValueError, TypeError):
        return None
    return parsed if parsed > 0 else None


def reconcile_ticker_message(raw_ticker):
    """Sync known pipe-delimited ticker segments with the device's live screen data.

    Preserves segment order and leaves any unknown/custom server segments verbatim.
    """
    if not raw_ticker or not TICKER_SYNC_WITH_SCREENS:
        return raw_ticker
    if "|" not in raw_ticker:
        return raw_ticker

    updated = []
    for raw_part in raw_ticker.split("|"):
        part = raw_part.strip()
        if not part:
            continue
        lower = part.lower()

        if lower.startswith("fgi:") and fear_greed_value is not None:
            val = max(0, min(100, int(round(fear_greed_value))))
            part = "FGI: {} ({})".format(val, _format_fgi_title_label(val))
        elif lower.startswith("fast fee:") and mempool_fees is not None:
            fast_fee = int(mempool_fees[0])
            unit = "sat/vB" if fast_fee == 1 else "sats/vB"
            part = "Fast Fee: {} {}".format(fast_fee, unit)
        elif lower.startswith("diff adj:") and difficulty_data is not None:
            _, diff_change, remaining_blocks, _ = difficulty_data
            part = "Diff Adj: {:+.1f}% in {} blocks".format(
                diff_change, remaining_blocks
            )
        elif lower.startswith("hash:") and hashrate_data is not None:
            curr_eh = hashrate_data[0]
            if curr_eh >= 1000.0:
                part = "Hash: {:.2f} ZH/s".format(curr_eh / 1000.0)
            else:
                part = "Hash: {:.0f} EH/s".format(curr_eh)
        elif lower.startswith("diff:") and hashrate_data is not None and hashrate_data[1] > 0:
            part = "Diff: {:.0f}T".format(hashrate_data[1])
        elif lower.startswith("ath:") and btc_ath_usd and btc_ath_usd > 0:
            live_price = _parse_displayed_price_float(last_displayed_btc_price)
            if live_price is not None:
                ath_int = int(round(btc_ath_usd))
                if live_price >= ath_int:
                    part = "ATH: {} (NEW ATH!)".format(int(round(live_price)))
                else:
                    drawdown_pct = ((live_price - ath_int) / ath_int) * 100.0
                    part = "ATH: {} ({:+.0f}%)".format(ath_int, drawdown_pct)
        elif (
            lower.startswith("24h chg:")
            and not PRICE_CHART_PHOTO_MODE
            and price_chart_count >= TICKER_SYNC_MIN_CHART_BUCKETS
        ):
            first_price = price_chart_open[_chart_index(0)]
            last_price = _chart_close(price_chart_count - 1)
            if first_price > 0:
                chg_pct = ((last_price - first_price) * 100.0) / first_price
                part = "24h Chg: {:+.1f}%".format(chg_pct)

        updated.append(part)
    return " | ".join(updated) if updated else raw_ticker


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


def _parse_cmc_fear_greed(payload):
    """Extract an integer Fear & Greed score (0-100) from a CMC chart payload."""
    if not isinstance(payload, dict):
        return None
    data = payload.get("data")
    if not isinstance(data, dict):
        return None
    raw_score = None
    historical = data.get("historicalValues")
    if isinstance(historical, dict):
        now_entry = historical.get("now")
        if isinstance(now_entry, dict) and now_entry.get("score") is not None:
            raw_score = now_entry.get("score")
    if raw_score is None:
        data_list = data.get("dataList")
        if isinstance(data_list, list) and data_list:
            latest = data_list[-1]
            if isinstance(latest, dict):
                raw_score = latest.get("score")
    if raw_score is None:
        return None
    try:
        value = int(round(float(raw_score)))
    except (ValueError, TypeError):
        return None
    if 0 <= value <= 100:
        return value
    return None


def _parse_alternative_fear_greed(payload):
    """Extract an integer Fear & Greed score (0-100) from an alternative.me payload."""
    try:
        value = int(payload["data"][0]["value"])
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if 0 <= value <= 100:
        return value
    return None


def _fear_greed_fetch_order():
    """Return the ordered tuple of Fear & Greed sources to attempt."""
    primary = (FEAR_GREED_SOURCE or "cmc").strip().lower()
    if primary == "alternative":
        return ("alternative", "cmc") if FEAR_GREED_FALLBACK_ENABLED else ("alternative",)
    return ("cmc", "alternative") if FEAR_GREED_FALLBACK_ENABLED else ("cmc",)


def _fetch_fear_greed_from_cmc():
    """Fetch the latest Fear & Greed index (0-100) from CoinMarketCap."""
    now = int(time.time())
    if now < 1700000000:
        timed_print("Fear & Greed (CMC) skipped: clock not synced")
        return None
    url = (
        FEAR_GREED_CMC_API_URL
        + f"?start={now - FEAR_GREED_CMC_WINDOW_SECONDS}&end={now}"
    )
    response = None
    try:
        response = matrixportal.network.requests.get(url, timeout=10)
        if response.status_code != 200:
            timed_print("Fear & Greed (CMC) bad status:", response.status_code)
            return None
        value = _parse_cmc_fear_greed(response.json())
        if value is not None:
            return value
        timed_print("Fear & Greed (CMC) invalid payload")
    except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
        timed_print("Fear & Greed (CMC) Err:", e)
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass
    return None


def _fetch_fear_greed_from_alternative():
    """Fetch the latest Fear & Greed index (0-100) from alternative.me."""
    response = None
    try:
        response = matrixportal.network.requests.get(
            FEAR_GREED_API_URL, timeout=10
        )
        if response.status_code != 200:
            timed_print("Fear & Greed (Alternative.me) bad status:", response.status_code)
            return None
        value = _parse_alternative_fear_greed(response.json())
        if value is not None:
            return value
        timed_print("Fear & Greed (Alternative.me) invalid payload")
    except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
        timed_print("Fear & Greed (Alternative.me) Err:", e)
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass
    return None


def fetch_fear_greed_index():
    """Fetch the latest Fear & Greed index (0-100) with primary/fallback feeds."""
    sources = _fear_greed_fetch_order()
    for index, source in enumerate(sources):
        if index > 0:
            timed_print("Fear & Greed falling back to:", source)
        if source == "cmc":
            value = _fetch_fear_greed_from_cmc()
        else:
            value = _fetch_fear_greed_from_alternative()
        if value is not None:
            return value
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
    idle_level = max(1, round(active_dim_level * FEAR_GREED_IDLE_DIM_LEVEL / 10))
    fear_greed_palette[GAUGE_WHITE_INDEX] = dim_color(0xFFFFFF, active_dim_level)
    for index, zone in enumerate(FEAR_GREED_ZONES):
        level = active_dim_level if index == active else idle_level
        fear_greed_palette[1 + index] = dim_color(zone[2], level)
    fear_greed_palette[GAUGE_LABEL_INDEX] = dim_color(
        FEAR_GREED_ZONES[active][2], active_dim_level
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


def _is_night_dim_hour(hour, start_hour, end_hour):
    """Return True when local hour falls inside [start_hour, end_hour)."""
    if start_hour == end_hour:
        return False
    if start_hour < end_hour:
        return start_hour <= hour < end_hour
    return hour >= start_hour or hour < end_hour


def get_target_dim_level(local_hour=None):
    """Determine the target brightness level (1..10) for the current local hour."""
    if not NIGHT_DIM_ENABLED:
        return max(1, min(int(GLOBAL_DIM_LEVEL), 10))
    if local_hour is None:
        local_hour = get_local_time_struct().tm_hour
    if _is_night_dim_hour(local_hour, NIGHT_DIM_START_HOUR, NIGHT_DIM_END_HOUR):
        return max(1, min(int(NIGHT_DIM_LEVEL), 10))
    return max(1, min(int(GLOBAL_DIM_LEVEL), 10))


def apply_dim_level(level):
    """Re-apply brightness level to dashboard text and all bitmap palettes."""
    global active_dim_level
    active_dim_level = max(1, min(int(level), 10))
    for text_index, color in DASHBOARD_TEXT_COLORS:
        try:
            matrixportal.set_text_color(dim_color(color, active_dim_level), text_index)
        except Exception:
            pass
    _update_price_chart_palette(active_dim_level)
    _update_network_stats_palette(active_dim_level)
    _update_xmas_snow_palette(active_dim_level)
    if fear_greed_palette is not None:
        fear_greed_palette[GAUGE_WHITE_INDEX] = dim_color(0xFFFFFF, active_dim_level)
        if fear_greed_value is not None:
            active = _fear_greed_zone_index(fear_greed_value)
            idle_level = max(1, round(active_dim_level * FEAR_GREED_IDLE_DIM_LEVEL / 10))
            for index, zone in enumerate(FEAR_GREED_ZONES):
                band_level = active_dim_level if index == active else idle_level
                fear_greed_palette[1 + index] = dim_color(zone[2], band_level)
            fear_greed_palette[GAUGE_LABEL_INDEX] = dim_color(
                FEAR_GREED_ZONES[active][2], active_dim_level
            )


def update_night_dimming(current_time, force=False):
    """Check the night-dim schedule periodically and apply level changes."""
    global last_night_dim_check
    if (
        not force
        and last_night_dim_check is not None
        and current_time - last_night_dim_check < NIGHT_DIM_CHECK_INTERVAL
    ):
        return
    last_night_dim_check = current_time
    try:
        target = get_target_dim_level()
    except Exception as e:
        timed_print("Night dim check Err:", e)
        return
    if target != active_dim_level:
        apply_dim_level(target)
        timed_print(f"Brightness dim level: {active_dim_level}")


def _measure_bitmap_text(font, text, tight=False):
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


def _draw_bitmap_text(bitmap, font, text, x, top, color_index, tight=False):
    _, text_top = _measure_bitmap_text(font, text, tight=tight)
    cursor = x
    for character in text:
        glyph = font.get_glyph(ord(character))
        if glyph is None:
            continue
        glyph_y = top + (-glyph.height - glyph.dy - text_top)
        x_offset = 0 if tight else glyph.dx
        # 4x6-lean.bdf defines '+' as a tall 3x5 cross; trim its top/bottom rows
        # so '+' renders as a square 3x3 glyph aligned with '-' and 5x8-lean.bdf.
        trim_tall_plus = character == "+" and glyph.width == 3 and glyph.height == 5
        for row in range(glyph.height):
            if trim_tall_plus and (row == 0 or row == 4):
                continue
            for column in range(glyph.width):
                if glyph.bitmap[column, row]:
                    px = cursor + x_offset + column
                    py = glyph_y + row
                    if 0 <= px < 64 and 0 <= py < 32:
                        bitmap[px, py] = color_index
        if tight:
            cursor += 2 if character == " " else glyph.width + 1
        else:
            cursor += max(glyph.shift_x, glyph.dx + glyph.width + 1)


def _draw_progress_bar(
    bitmap, x, y, width, height, progress, fill_color, track_color, show_ticks=None
):
    if show_ticks is None:
        show_ticks = STATS_PROGRESS_BAR_TICKS
    clamped = max(0.0, min(float(progress), 1.0))
    for col in range(x, x + width):
        bitmap[col, y] = track_color
        bitmap[col, y + height - 1] = track_color
    for row in range(y, y + height):
        bitmap[x, row] = track_color
        bitmap[x + width - 1, row] = track_color
    inner_width = max(0, width - 2)
    filled = round(inner_width * clamped)
    # Quarter-epoch tick markers on the unfilled portion of the track
    if show_ticks and height >= 4:
        for quarter in (1, 2, 3):
            tick_x = x + 1 + (inner_width * quarter) // 4
            if tick_x > x + filled:
                bitmap[tick_x, y + 1] = track_color
                bitmap[tick_x, y + height - 2] = track_color
    for col in range(x + 1, x + 1 + filled):
        for row in range(y + 1, y + height - 1):
            bitmap[col, row] = fill_color


def _halving_stats(block_height):
    epoch = block_height // HALVING_INTERVAL
    blocks_into = block_height % HALVING_INTERVAL
    blocks_left = HALVING_INTERVAL - blocks_into
    progress = blocks_into / HALVING_INTERVAL
    days_left = max(0, round(blocks_left * 10 / 1440))
    next_subsidy = 50.0 / (2 ** (epoch + 1))
    return epoch, blocks_left, progress, days_left, next_subsidy


def render_halving_screen(block_height):
    """Render Bitcoin halving countdown, progress bar, and next subsidy."""
    if network_stats_bitmap is None or block_height is None or block_height <= 0:
        return
    network_stats_bitmap.fill(0)
    _, blocks_left, progress, days_left, next_subsidy = _halving_stats(block_height)

    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "HALVING", 2, 1, STATS_ORANGE, tight=True
    )
    pct_text = "{:.1f}%".format(progress * 100)
    pct_w, _ = _measure_bitmap_text(chart_loading_font, pct_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        pct_text,
        62 - pct_w,
        1,
        STATS_WHITE,
        tight=True,
    )

    blocks_text = "{:,}".format(blocks_left)
    blocks_w, _ = _measure_bitmap_text(chart_header_font, blocks_text, tight=True)
    unit_text = "BLK"
    unit_w, _ = _measure_bitmap_text(chart_loading_font, unit_text, tight=True)
    total_w = blocks_w + 3 + unit_w
    start_x = max(1, (64 - total_w) // 2)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_header_font,
        blocks_text,
        start_x,
        9,
        STATS_WHITE,
        tight=True,
    )
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        unit_text,
        start_x + blocks_w + 3,
        10,
        STATS_CYAN,
        tight=True,
    )

    _draw_progress_bar(
        network_stats_bitmap, 2, 18, 60, 6, progress, STATS_ORANGE, STATS_DIM
    )

    days_text = "~{}D".format(days_left)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, days_text, 2, 26, STATS_CYAN, tight=True
    )
    subsidy_text = (
        "{:.2f}BTC".format(next_subsidy)
        if next_subsidy >= 1.0
        else "{:.3f}B".format(next_subsidy)
    )
    sub_w, _ = _measure_bitmap_text(chart_loading_font, subsidy_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        subsidy_text,
        62 - sub_w,
        26,
        STATS_AMBER,
        tight=True,
    )


def fetch_mempool_fees():
    """Fetch recommended fees (sat/vB) from mempool.space (non-fatal)."""
    response = None
    try:
        response = matrixportal.network.requests.get(MEMPOOL_FEES_API_URL, timeout=10)
        if response.status_code != 200:
            timed_print("Mempool fees bad status:", response.status_code)
            return None
        data = response.json()
        if not isinstance(data, dict):
            return None
        hour_fee = data.get("hourFee")
        half_hour_fee = data.get("halfHourFee")
        fastest_fee = data.get("fastestFee")
        if any(
            v is None or isinstance(v, bool)
            for v in (hour_fee, half_hour_fee, fastest_fee)
        ):
            return None
        parsed = (
            max(0, int(round(float(hour_fee)))),
            max(0, int(round(float(half_hour_fee)))),
            max(0, int(round(float(fastest_fee)))),
        )
        return parsed
    except (OSError, ValueError, KeyError, TypeError) as e:
        timed_print("Mempool fees Err:", e)
        return None
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass


def update_mempool_fees(current_time):
    """Refresh mempool.space recommended fees independently of rotation."""
    global mempool_fees, last_mempool_fetch, network_stats_render_key
    if not MEMPOOL_ENABLED:
        return
    if (
        last_mempool_fetch is None
        or current_time - last_mempool_fetch >= MEMPOOL_REFRESH_INTERVAL
    ):
        fees = fetch_mempool_fees()
        last_mempool_fetch = current_time
        if fees is not None:
            timed_print(f"Mempool fees (sat/vB): low={fees[0]}, med={fees[1]}, fast={fees[2]}")
            if fees != mempool_fees:
                mempool_fees = fees
                if display_mode == "mempool":
                    network_stats_render_key = None
                    render_network_stats("mempool")


def render_mempool_screen(fees):
    """Render LOW / MED / FAST sat/vB fees and fee-pressure blocks."""
    if network_stats_bitmap is None or fees is None:
        return
    network_stats_bitmap.fill(0)
    hour_fee, half_hour_fee, fastest_fee = fees

    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "MEMPOOL", 2, 1, STATS_CYAN, tight=True
    )
    unit_w, _ = _measure_bitmap_text(chart_loading_font, "SAT/VB", tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        "SAT/VB",
        62 - unit_w,
        1,
        STATS_DIM,
        tight=True,
    )

    fast_color = STATS_RED if fastest_fee >= 30 else STATS_ORANGE
    tiers = (
        ("LOW", hour_fee, STATS_GREEN, 2),
        ("MED", half_hour_fee, STATS_AMBER, 23),
        ("FAST", fastest_fee, fast_color, 44),
    )
    max_fee = max(fastest_fee, half_hour_fee, hour_fee, 1)
    slot_w = 18

    for label, fee, color, slot_x in tiers:
        lbl_w, _ = _measure_bitmap_text(chart_loading_font, label, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            label,
            slot_x + (slot_w - lbl_w) // 2,
            9,
            color,
            tight=True,
        )
        fee_text = str(fee) if fee < 1000 else "{:.0f}K".format(fee / 1000)
        val_font = chart_header_font if len(fee_text) <= 3 else chart_loading_font
        val_top = 16 if val_font is chart_header_font else 17
        val_w, _ = _measure_bitmap_text(val_font, fee_text, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            val_font,
            fee_text,
            slot_x + max(0, (slot_w - val_w) // 2),
            val_top,
            STATS_WHITE,
            tight=True,
        )
        ratio = max(0.2, min(1.0, fee / max_fee))
        _draw_progress_bar(
            network_stats_bitmap,
            slot_x,
            25,
            slot_w,
            6,
            ratio,
            color,
            STATS_DIM,
            show_ticks=False,
        )


def fetch_difficulty_adjustment():
    """Fetch Bitcoin difficulty epoch progress from mempool.space (non-fatal)."""
    response = None
    try:
        response = matrixportal.network.requests.get(DIFFICULTY_API_URL, timeout=10)
        if response.status_code != 200:
            timed_print("Difficulty bad status:", response.status_code)
            return None
        data = response.json()
        if not isinstance(data, dict):
            return None
        progress_pct = data.get("progressPercent")
        diff_change = data.get("difficultyChange")
        remaining_blocks = data.get("remainingBlocks")
        if any(
            v is None or isinstance(v, bool)
            for v in (progress_pct, diff_change, remaining_blocks)
        ):
            return None
        progress_pct = max(0.0, min(100.0, float(progress_pct)))
        diff_change = float(diff_change)
        remaining_blocks = max(0, int(round(float(remaining_blocks))))
        remaining_ms = data.get("remainingTime")
        if remaining_ms is not None and not isinstance(remaining_ms, bool):
            remaining_days = max(0.0, float(remaining_ms) / 86400000.0)
        else:
            remaining_days = max(0.0, remaining_blocks * 10.0 / 1440.0)
        return (progress_pct, diff_change, remaining_blocks, remaining_days)
    except (OSError, ValueError, KeyError, TypeError) as e:
        timed_print("Difficulty Err:", e)
        return None
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass


def update_difficulty_adjustment(current_time):
    """Refresh difficulty epoch data independently of display rotation."""
    global difficulty_data, last_difficulty_fetch, network_stats_render_key
    if not DIFFICULTY_ENABLED:
        return
    if (
        last_difficulty_fetch is None
        or current_time - last_difficulty_fetch >= DIFFICULTY_REFRESH_INTERVAL
    ):
        parsed = fetch_difficulty_adjustment()
        last_difficulty_fetch = current_time
        if parsed is not None:
            timed_print(
                f"Difficulty adj: {parsed[1]:+.2f}% ({parsed[0]:.1f}%, {parsed[2]} blk)"
            )
            if parsed != difficulty_data:
                difficulty_data = parsed
                if display_mode == "difficulty":
                    network_stats_render_key = None
                    render_network_stats("difficulty")


def render_difficulty_screen(diff_data):
    """Render Bitcoin difficulty retarget estimate and epoch progress bar."""
    if network_stats_bitmap is None or diff_data is None:
        return
    network_stats_bitmap.fill(0)
    progress_pct, diff_change, remaining_blocks, remaining_days = diff_data
    trend_color = STATS_GREEN if diff_change >= 0 else STATS_RED

    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "DIFF", 2, 1, STATS_CYAN, tight=True
    )
    pct_text = "{:.1f}%".format(progress_pct)
    pct_w, _ = _measure_bitmap_text(chart_loading_font, pct_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        pct_text,
        62 - pct_w,
        1,
        STATS_WHITE,
        tight=True,
    )

    change_text = "{:+.1f}%".format(diff_change)
    chg_w, _ = _measure_bitmap_text(chart_header_font, change_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_header_font,
        change_text,
        max(1, (64 - chg_w) // 2),
        9,
        trend_color,
        tight=True,
    )

    _draw_progress_bar(
        network_stats_bitmap, 2, 18, 60, 6, progress_pct / 100.0, trend_color, STATS_DIM
    )

    blk_text = "{} BLK".format(remaining_blocks)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, blk_text, 2, 26, STATS_WHITE, tight=True
    )
    if remaining_days >= 1.0:
        eta_text = "~{:.1f}D".format(remaining_days)
    else:
        eta_text = "~{}H".format(max(1, round(remaining_days * 24)))
    eta_w, _ = _measure_bitmap_text(chart_loading_font, eta_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        eta_text,
        62 - eta_w,
        26,
        STATS_AMBER,
        tight=True,
    )


def get_today_btc_history_event(local_time=None):
    """Return today's historic Bitcoin milestone tuple, or None on ordinary days."""
    if not BTC_HISTORY_ENABLED:
        return None
    if BTC_HISTORY_PREVIEW_DATE is not None:
        return BTC_HISTORY_EVENTS.get(tuple(BTC_HISTORY_PREVIEW_DATE))
    if local_time is None:
        try:
            local_time = get_local_time_struct()
        except Exception:
            return None
    if local_time is None:
        return None
    year = getattr(local_time, "tm_year", None)
    if year is not None and year < 2020:
        return None
    return BTC_HISTORY_EVENTS.get((local_time.tm_mon, local_time.tm_mday))


def _draw_pixel_icon(bitmap, icon_name, origin_x, origin_y):
    rows = BTC_HISTORY_ICONS.get(icon_name)
    if not rows:
        return
    for row_idx, row_pixels in enumerate(rows):
        py = origin_y + row_idx
        if not (0 <= py < 32):
            continue
        for col_idx, pixel_ch in enumerate(row_pixels):
            color_idx = BTC_HISTORY_ICON_COLORS.get(pixel_ch, 0)
            if color_idx:
                px = origin_x + col_idx
                if 0 <= px < 64:
                    bitmap[px, py] = color_idx


def render_btc_history_screen(event):
    """Render a historic Bitcoin milestone with pixel-art icon, date, and title."""
    if network_stats_bitmap is None or event is None:
        return
    date_label, year_str, title_line1, title_line2, detail, icon_name = event
    network_stats_bitmap.fill(0)

    # Top bar: month/day on left, historic year on right, subtle divider below
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, date_label, 2, 1, STATS_ORANGE, tight=True
    )
    year_w, _ = _measure_bitmap_text(chart_loading_font, year_str, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        year_str,
        62 - year_w,
        1,
        STATS_CYAN,
        tight=True,
    )
    for col in range(2, 62):
        network_stats_bitmap[col, 7] = STATS_DIM

    # Left: 14x15 multi-color pixel-art icon (e.g. pizza slice on May 22)
    _draw_pixel_icon(network_stats_bitmap, icon_name, 2, 11)

    # Right: headline (5x8 when it fits, else 4x6), subtitle, and milestone detail
    text_x = 20
    max_width = 63 - text_x
    l1_w, _ = _measure_bitmap_text(chart_header_font, title_line1, tight=True)
    l1_font = chart_header_font if l1_w <= max_width else chart_loading_font
    _draw_bitmap_text(
        network_stats_bitmap, l1_font, title_line1, text_x, 10, STATS_WHITE, tight=True
    )
    l2_y = 18 if l1_font is chart_header_font else 17
    _, l2_top = _measure_bitmap_text(chart_loading_font, title_line2, tight=True)
    if l2_top < -5:
        l2_y = max(16, l2_y + (l2_top + 5))
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, title_line2, text_x, l2_y, STATS_AMBER, tight=True
    )
    if detail:
        _draw_bitmap_text(
            network_stats_bitmap, chart_loading_font, detail, text_x, 25, STATS_CYAN, tight=True
        )


def _block_1m_state(block_height):
    """Return ('countdown'|'celebrate', value, progress) for Block 1,000,000, or None."""
    if not BLOCK_1M_ENABLED or block_height is None or block_height <= 0:
        return None
    if block_height < BLOCK_1M_TARGET:
        remaining = BLOCK_1M_TARGET - block_height
        progress = block_height / float(BLOCK_1M_TARGET)
        return ("countdown", remaining, progress)
    if block_height < BLOCK_1M_TARGET + BLOCK_1M_CELEBRATE_BLOCKS:
        return ("celebrate", block_height, 1.0)
    return None


def render_block_1m_screen(block_height):
    """Render Block 1,000,000 countdown progress or milestone celebration."""
    if network_stats_bitmap is None:
        return
    state = _block_1m_state(block_height)
    if state is None:
        return
    network_stats_bitmap.fill(0)
    kind, value, progress = state
    if kind == "celebrate":
        for col in range(2, 62):
            network_stats_bitmap[col, 0] = STATS_ORANGE
            network_stats_bitmap[col, 31] = STATS_ORANGE
        title = "MILLIONTH BLOCK"
        title_w, _ = _measure_bitmap_text(chart_loading_font, title, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            title,
            max(1, (64 - title_w) // 2),
            4,
            STATS_AMBER,
            tight=True,
        )
        num_text = str(BLOCK_1M_TARGET)
        num_font = big_number_font if big_number_font is not None else chart_header_font
        num_w, _ = _measure_bitmap_text(num_font, num_text, tight=True)
        num_y = 14 if num_font is big_number_font else 16
        _draw_bitmap_text(
            network_stats_bitmap,
            num_font,
            num_text,
            max(1, (64 - num_w) // 2),
            num_y,
            STATS_WHITE,
            tight=True,
        )
        return

    remaining = value
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "BLOCK 1M", 2, 1, STATS_ORANGE, tight=True
    )
    pct_text = "{:.1f}%".format(progress * 100.0)
    pct_w, _ = _measure_bitmap_text(chart_loading_font, pct_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        pct_text,
        62 - pct_w,
        1,
        STATS_WHITE,
        tight=True,
    )

    rem_text = str(remaining)
    rem_w, _ = _measure_bitmap_text(chart_header_font, rem_text, tight=True)
    blk_w, _ = _measure_bitmap_text(chart_loading_font, "BLK", tight=True)
    hero_x = max(2, (64 - (rem_w + 3 + blk_w)) // 2)
    _draw_bitmap_text(
        network_stats_bitmap, chart_header_font, rem_text, hero_x, 9, STATS_WHITE, tight=True
    )
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        "BLK",
        hero_x + rem_w + 3,
        10,
        STATS_AMBER,
        tight=True,
    )

    _draw_progress_bar(
        network_stats_bitmap, 2, 18, 60, 6, progress, STATS_ORANGE, STATS_DIM
    )

    height_text = str(block_height)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, height_text, 2, 26, STATS_CYAN, tight=True
    )
    eta_days = remaining * 10.0 / 1440.0
    if eta_days >= 1.0:
        eta_text = "{}D".format(int(round(eta_days)))
    else:
        eta_text = "{}H".format(max(1, int(round(remaining * 10.0 / 60.0))))
    eta_w, _ = _measure_bitmap_text(chart_loading_font, eta_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        eta_text,
        62 - eta_w,
        26,
        STATS_AMBER,
        tight=True,
    )


def _parse_hashrate_payload(payload):
    """Parse mempool.space hashrate JSON into (curr_eh, diff_t, points_eh)."""
    if not isinstance(payload, dict):
        return None
    raw_curr = payload.get("currentHashrate")
    if raw_curr is None or isinstance(raw_curr, bool):
        return None
    try:
        curr_eh = float(raw_curr) / 1e18
    except (ValueError, TypeError):
        return None
    if curr_eh <= 0:
        return None
    raw_diff = payload.get("currentDifficulty")
    diff_t = 0.0
    if raw_diff is not None and not isinstance(raw_diff, bool):
        try:
            diff_t = max(0.0, float(raw_diff) / 1e12)
        except (ValueError, TypeError):
            diff_t = 0.0
    points = []
    raw_list = payload.get("hashrates")
    if isinstance(raw_list, list):
        for entry in raw_list[-30:]:
            if not isinstance(entry, dict):
                continue
            val = entry.get("avgHashrate")
            if val is None or isinstance(val, bool):
                continue
            try:
                eh = float(val) / 1e18
            except (ValueError, TypeError):
                continue
            if eh > 0:
                points.append(round(eh, 1))
    if not points:
        points.append(round(curr_eh, 1))
    return (round(curr_eh, 1), round(diff_t, 1), tuple(points))


def fetch_hashrate_stats():
    """Fetch 30-day Bitcoin network hashrate from mempool.space (non-fatal)."""
    response = None
    try:
        response = matrixportal.network.requests.get(HASHRATE_API_URL, timeout=10)
        if response.status_code != 200:
            timed_print("Hashrate bad status:", response.status_code)
            return None
        parsed = _parse_hashrate_payload(response.json())
        if parsed is not None:
            return parsed
        timed_print("Hashrate invalid payload")
    except (OSError, ValueError, KeyError, TypeError) as e:
        timed_print("Hashrate Err:", e)
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass
    return None


def update_hashrate_stats(current_time):
    """Refresh network hashrate data independently of display rotation."""
    global hashrate_data, last_hashrate_fetch, network_stats_render_key
    if not HASHRATE_ENABLED:
        return
    if (
        last_hashrate_fetch is None
        or current_time - last_hashrate_fetch >= HASHRATE_REFRESH_INTERVAL
    ):
        parsed = fetch_hashrate_stats()
        last_hashrate_fetch = current_time
        if parsed is not None:
            timed_print(f"Hashrate: {parsed[0]:.0f} EH/s ({parsed[1]:.0f}T)")
            if parsed != hashrate_data:
                hashrate_data = parsed
                if display_mode == "hashrate":
                    network_stats_render_key = None
                    render_network_stats("hashrate")


def render_hashrate_screen(hr_data):
    """Render network hashrate (EH/S or ZH/S), difficulty, and 30d sparkline."""
    if network_stats_bitmap is None or hr_data is None:
        return
    network_stats_bitmap.fill(0)
    curr_eh, diff_t, points = hr_data

    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "HASHRATE", 2, 1, STATS_ORANGE, tight=True
    )
    if diff_t > 0:
        diff_text = "{:.0f}T".format(diff_t)
        diff_w, _ = _measure_bitmap_text(chart_loading_font, diff_text, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            diff_text,
            62 - diff_w,
            1,
            STATS_CYAN,
            tight=True,
        )

    if curr_eh >= 1000.0:
        val_text = "{:.2f}".format(curr_eh / 1000.0)
        unit_text = "ZH/S"
    else:
        val_text = "{:.0f}".format(curr_eh)
        unit_text = "EH/S"
    val_w, _ = _measure_bitmap_text(chart_header_font, val_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap, chart_header_font, val_text, 2, 9, STATS_WHITE, tight=True
    )
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        unit_text,
        2 + val_w + 2,
        10,
        STATS_AMBER,
        tight=True,
    )

    trend_color = STATS_GREEN
    if len(points) >= 2 and points[0] > 0:
        delta_pct = ((points[-1] - points[0]) / points[0]) * 100.0
        trend_color = STATS_GREEN if delta_pct >= 0 else STATS_RED
        delta_text = "{:+.0f}%".format(delta_pct)
        delta_w, _ = _measure_bitmap_text(chart_loading_font, delta_text, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            delta_text,
            62 - delta_w,
            10,
            trend_color,
            tight=True,
        )

    if len(points) == 1:
        for col in range(2, 62):
            network_stats_bitmap[col, 24] = trend_color
        network_stats_bitmap[61, 24] = STATS_WHITE
        return

    low = min(points)
    high = max(points)
    span = max(high - low, 1.0)
    coords = []
    count = len(points)
    for idx, val in enumerate(points):
        px = 2 + int(round(idx * 59.0 / (count - 1)))
        py = 30 - int(round(((val - low) / span) * 12.0))
        coords.append((px, py))

    for idx in range(len(coords) - 1):
        x0, y0 = coords[idx]
        x1, y1 = coords[idx + 1]
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for step in range(steps + 1):
            cx = int(round(x0 + (x1 - x0) * step / steps))
            cy = int(round(y0 + (y1 - y0) * step / steps))
            if 0 <= cx < 64 and 0 <= cy < 32:
                network_stats_bitmap[cx, cy] = trend_color
    last_x, last_y = coords[-1]
    network_stats_bitmap[last_x, last_y] = STATS_WHITE


def _parse_lightning_payload(payload):
    """Parse mempool.space Lightning stats JSON into (btc_capacity, nodes, channels)."""
    if not isinstance(payload, dict):
        return None
    latest = payload.get("latest") if isinstance(payload.get("latest"), dict) else payload
    raw_cap = latest.get("total_capacity")
    raw_nodes = latest.get("node_count")
    raw_chans = latest.get("channel_count")
    if any(
        v is None or isinstance(v, bool) for v in (raw_cap, raw_nodes, raw_chans)
    ):
        return None
    try:
        cap_btc = max(0, int(round(float(raw_cap) / 1e8)))
        nodes = max(0, int(round(float(raw_nodes))))
        chans = max(0, int(round(float(raw_chans))))
    except (ValueError, TypeError):
        return None
    if cap_btc <= 0 and nodes <= 0:
        return None
    return (cap_btc, nodes, chans)


def _format_compact_count(count):
    """Format large counts cleanly for 64x32 labels (e.g. 16230 -> 16.2K)."""
    if count >= 1000000:
        return "{:.1f}M".format(count / 1000000.0)
    if count >= 1000:
        return "{:.1f}K".format(count / 1000.0)
    return str(count)


def fetch_lightning_stats():
    """Fetch public Lightning Network stats from mempool.space (non-fatal)."""
    response = None
    try:
        response = matrixportal.network.requests.get(LIGHTNING_API_URL, timeout=10)
        if response.status_code != 200:
            timed_print("Lightning bad status:", response.status_code)
            return None
        parsed = _parse_lightning_payload(response.json())
        if parsed is not None:
            return parsed
        timed_print("Lightning invalid payload")
    except (OSError, ValueError, KeyError, TypeError) as e:
        timed_print("Lightning Err:", e)
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass
    return None


def update_lightning_stats(current_time):
    """Refresh Lightning Network stats independently of display rotation."""
    global lightning_data, last_lightning_fetch, network_stats_render_key
    if not LIGHTNING_ENABLED:
        return
    if (
        last_lightning_fetch is None
        or current_time - last_lightning_fetch >= LIGHTNING_REFRESH_INTERVAL
    ):
        parsed = fetch_lightning_stats()
        last_lightning_fetch = current_time
        if parsed is not None:
            timed_print(
                f"Lightning: {parsed[0]} BTC, {parsed[1]} nodes, {parsed[2]} chans"
            )
            if parsed != lightning_data:
                lightning_data = parsed
                if display_mode == "lightning":
                    network_stats_render_key = None
                    render_network_stats("lightning")


def render_lightning_screen(ln_data):
    """Render public Lightning Network capacity, nodes, and channels."""
    if network_stats_bitmap is None or ln_data is None:
        return
    network_stats_bitmap.fill(0)
    cap_btc, nodes, chans = ln_data

    title = "LIGHTNING"
    title_w, _ = _measure_bitmap_text(chart_loading_font, title, tight=False)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        title,
        max(1, (64 - title_w) // 2),
        1,
        STATS_AMBER,
        tight=False,
    )

    _draw_pixel_icon(network_stats_bitmap, "bolt", 2, 11)

    cap_text = str(cap_btc)
    cap_w, _ = _measure_bitmap_text(chart_header_font, cap_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap, chart_header_font, cap_text, 19, 9, STATS_WHITE, tight=True
    )
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        "BTC",
        19 + cap_w + 3,
        10,
        STATS_ORANGE,
        tight=True,
    )
    nodes_text = "{} NODES".format(_format_compact_count(nodes))
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, nodes_text, 19, 18, STATS_CYAN, tight=True
    )
    chans_text = "{} CHANS".format(_format_compact_count(chans))
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, chans_text, 19, 25, STATS_GREEN, tight=True
    )


def _parse_ath_coingecko(payload):
    """Extract BTC USD All-Time High integer from CoinGecko markets payload."""
    if not isinstance(payload, list) or not payload or not isinstance(payload[0], dict):
        return None
    raw = payload[0].get("ath")
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = int(round(float(raw)))
    except (ValueError, TypeError):
        return None
    return value if value > 0 else None


def _parse_ath_coinpaprika(payload):
    """Extract BTC USD All-Time High integer from CoinPaprika ticker payload."""
    if not isinstance(payload, dict):
        return None
    quotes = payload.get("quotes")
    if not isinstance(quotes, dict):
        return None
    usd = quotes.get("USD")
    if not isinstance(usd, dict):
        return None
    raw = usd.get("ath_price")
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = int(round(float(raw)))
    except (ValueError, TypeError):
        return None
    return value if value > 0 else None


def fetch_btc_ath():
    """Fetch BTC USD All-Time High from CoinGecko with CoinPaprika fallback."""
    for name, url, parser in (
        ("CoinGecko", ATH_COINGECKO_API_URL, _parse_ath_coingecko),
        ("CoinPaprika", ATH_COINPAPRIKA_API_URL, _parse_ath_coinpaprika),
    ):
        response = None
        try:
            response = matrixportal.network.requests.get(url, timeout=10)
            if response.status_code != 200:
                timed_print(f"ATH ({name}) bad status:", response.status_code)
                continue
            value = parser(response.json())
            if value is not None:
                return value
            timed_print(f"ATH ({name}) invalid payload")
        except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
            timed_print(f"ATH ({name}) Err:", e)
        finally:
            if response is not None:
                try:
                    response.close()
                except Exception:
                    pass
    return None


def update_btc_ath(current_time):
    """Periodically refresh the baseline BTC USD All-Time High."""
    global btc_ath_usd, last_ath_fetch
    if not ATH_ENABLED:
        return
    if (
        last_ath_fetch is None
        or current_time - last_ath_fetch >= ATH_REFRESH_INTERVAL
    ):
        fetched = fetch_btc_ath()
        last_ath_fetch = current_time
        if fetched is not None:
            btc_ath_usd = max(btc_ath_usd, ATH_FLOOR_USD, fetched)
            timed_print(f"BTC ATH baseline: {btc_ath_usd}")


def record_btc_ath_price(btc_price, current_time):
    """Check a live BTC price against the known ATH and trigger celebration on breakout."""
    global btc_ath_usd, ath_celebration_price, ath_celebration_started
    global ath_last_interrupt_price, ath_last_interrupt_time
    global ath_pending_interrupt, network_stats_render_key

    if not ATH_ENABLED or btc_price is None or isinstance(btc_price, bool):
        return
    try:
        price_int = int(round(float(btc_price)))
    except (ValueError, TypeError):
        return
    baseline = max(btc_ath_usd, ATH_FLOOR_USD)
    if price_int <= baseline:
        return

    btc_ath_usd = price_int
    ath_celebration_price = price_int
    ath_celebration_started = current_time
    timed_print(f"NEW ALL TIME HIGH: {price_int}")

    should_interrupt = False
    if ath_last_interrupt_time is None or ath_last_interrupt_price is None:
        should_interrupt = True
    elif current_time - ath_last_interrupt_time >= ATH_RETRIGGER_COOLDOWN:
        should_interrupt = True
    elif ath_last_interrupt_price > 0:
        step_pct = (
            (price_int - ath_last_interrupt_price) * 100.0 / ath_last_interrupt_price
        )
        if step_pct >= ATH_RETRIGGER_MIN_STEP_PCT:
            should_interrupt = True

    if should_interrupt:
        ath_pending_interrupt = True
        ath_last_interrupt_price = price_int
        ath_last_interrupt_time = current_time

    if display_mode == "all time high":
        network_stats_render_key = None
        render_network_stats("all time high")


def _active_ath_price(current_time):
    """Return the price to show on the ALL TIME HIGH screen, or None when inactive."""
    if not ATH_ENABLED:
        return None
    if ATH_PREVIEW_PRICE is not None:
        try:
            preview = int(round(float(ATH_PREVIEW_PRICE)))
            return preview if preview > 0 else None
        except (ValueError, TypeError):
            return None
    if ath_celebration_price is None or ath_celebration_started is None:
        return None
    if current_time - ath_celebration_started < ATH_CELEBRATE_DURATION:
        return ath_celebration_price
    return None


def _format_ath_price(price):
    """Return (text, font, tight) for bold comma-less ATH display up through 8+ figures."""
    price_int = max(0, int(round(price)))
    raw = str(price_int)
    font = big_number_font if big_number_font is not None else chart_header_font
    airy_w, _ = _measure_bitmap_text(font, raw, tight=False)
    if airy_w <= 60:
        return (raw, font, False)
    tight_w, _ = _measure_bitmap_text(font, raw, tight=True)
    if tight_w <= 62:
        return (raw, font, True)
    compact = "{:.2f}M".format(price_int / 1000000.0)
    compact_w, _ = _measure_bitmap_text(font, compact, tight=False)
    if compact_w <= 60:
        return (compact, font, False)
    compact = "{:.1f}M".format(price_int / 1000000.0)
    return (compact, font, True)


def render_ath_screen(price):
    """Render framed ALL TIME HIGH banner with bold comma-less price."""
    if network_stats_bitmap is None or price is None:
        return
    network_stats_bitmap.fill(0)
    for col in range(2, 62):
        network_stats_bitmap[col, 0] = STATS_GREEN
        network_stats_bitmap[col, 31] = STATS_GREEN

    title = "ALL TIME HIGH"
    title_w, _ = _measure_bitmap_text(chart_loading_font, title, tight=False)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        title,
        max(1, (64 - title_w) // 2),
        4,
        STATS_AMBER,
        tight=False,
    )

    price_text, font, tight = _format_ath_price(price)
    price_w, _ = _measure_bitmap_text(font, price_text, tight=tight)
    price_y = 14 if font is big_number_font else 16
    _draw_bitmap_text(
        network_stats_bitmap,
        font,
        price_text,
        max(1, (64 - price_w) // 2),
        price_y,
        STATS_WHITE,
        tight=tight,
    )


def _draw_macro_icon(bitmap, icon_name, origin_x, origin_y):
    """Draw a compact pixel-art icon from MACRO_ICONS into the shared 64x32 bitmap."""
    rows = MACRO_ICONS.get(icon_name)
    if not rows:
        return
    for row_idx, row_pixels in enumerate(rows):
        py = origin_y + row_idx
        if py < 0 or py >= 32:
            continue
        for col_idx, pixel_ch in enumerate(row_pixels):
            color_idx = BTC_HISTORY_ICON_COLORS.get(pixel_ch, 0)
            if color_idx:
                px = origin_x + col_idx
                if 0 <= px < 64:
                    bitmap[px, py] = color_idx


def _shift_iso_date_years(iso_date, years_back):
    """Return 'YYYY-MM-DD' shifted back by years_back (clamping Feb 29 -> Feb 28)."""
    if not isinstance(iso_date, str) or len(iso_date) < 10:
        return None
    try:
        year = int(iso_date[0:4]) - int(years_back)
        month = int(iso_date[5:7])
        day = int(iso_date[8:10])
    except ValueError:
        return None
    if month == 2 and day == 29:
        is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
        if not is_leap:
            day = 28
    return "{:04d}-{:02d}-{:02d}".format(year, month, day)


def _parse_us_debt_record(payload):
    """Extract (record_date, debt_usd) from a Treasury Fiscal Data payload."""
    if not isinstance(payload, dict):
        return None, None
    rows = payload.get("data")
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        return None, None
    row = rows[0]
    rec_date = row.get("record_date")
    raw_amt = row.get("tot_pub_debt_out_amt")
    try:
        amt = float(raw_amt)
    except (TypeError, ValueError):
        return None, None
    if amt <= 0:
        return None, None
    return rec_date, amt


def fetch_us_debt_stats():
    """Fetch latest US National Debt plus 1Y and 5Y prior figures from Treasury API."""
    def _fetch_one(url):
        response = None
        try:
            response = matrixportal.network.requests.get(url, timeout=10)
            if response.status_code != 200:
                return None, None
            return _parse_us_debt_record(response.json())
        except Exception as e:
            timed_print("US Debt fetch Err:", e)
            return None, None
        finally:
            if response is not None:
                try:
                    response.close()
                except Exception:
                    pass

    rec_date, latest_amt = _fetch_one(US_DEBT_API_URL)
    if latest_amt is None:
        return None
    debt_1y = None
    debt_5y = None
    date_1y = _shift_iso_date_years(rec_date, 1)
    if date_1y:
        _, debt_1y = _fetch_one(
            "{}&filter=record_date:lte:{}".format(US_DEBT_API_URL, date_1y)
        )
    date_5y = _shift_iso_date_years(rec_date, 5)
    if date_5y:
        _, debt_5y = _fetch_one(
            "{}&filter=record_date:lte:{}".format(US_DEBT_API_URL, date_5y)
        )
    return (latest_amt, debt_1y, debt_5y)


def update_us_debt_stats(current_time):
    """Refresh US National Debt data every US_DEBT_REFRESH_INTERVAL seconds."""
    global us_debt_data, last_us_debt_fetch
    if not US_DEBT_ENABLED:
        return
    if (
        last_us_debt_fetch is not None
        and current_time - last_us_debt_fetch < US_DEBT_REFRESH_INTERVAL
    ):
        return
    last_us_debt_fetch = current_time
    fetched = fetch_us_debt_stats()
    if fetched is not None:
        us_debt_data = fetched
        if display_mode == "us debt":
            render_network_stats("us debt")


def _format_compact_pct(pct_value):
    """Format signed percent delta concisely for 4x6-lean columns."""
    if pct_value is None:
        return "--"
    abs_val = abs(pct_value)
    sign = "+" if pct_value >= 0 else "-"
    if abs_val >= 1000.0:
        return "{}{:.1f}K%".format(sign, abs_val / 1000.0)
    if abs_val >= 10.0:
        return "{}{:.0f}%".format(sign, abs_val)
    return "{}{:.1f}%".format(sign, abs_val)


def _format_debt_trillions(amount_usd, detailed=True):
    """Format USD debt figure as '$40.81T' (detailed) or '$38T' (compact)."""
    if amount_usd is None or amount_usd <= 0:
        return "--"
    if amount_usd >= 1e12:
        t_val = amount_usd / 1e12
        if detailed:
            return "${:.2f}T".format(t_val)
        if t_val >= 10.0:
            return "${:.0f}T".format(t_val)
        return "${:.1f}T".format(t_val)
    return "${:.0f}B".format(amount_usd / 1e9)


def render_us_debt_screen(debt_tuple):
    """Render US National Debt hero figure with 1Y and 5Y growth comparison."""
    if network_stats_bitmap is None or not debt_tuple or debt_tuple[0] is None:
        return
    latest_amt, debt_1y, debt_5y = debt_tuple
    network_stats_bitmap.fill(0)

    _draw_macro_icon(network_stats_bitmap, "us_flag", 2, 1)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "US DEBT", 14, 2, STATS_WHITE, tight=False
    )

    hero = _format_debt_trillions(latest_amt, detailed=True)
    hero_w, _ = _measure_bitmap_text(chart_header_font, hero, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_header_font,
        hero,
        max(1, (64 - hero_w) // 2),
        9,
        STATS_RED,
        tight=True,
    )

    # Shift 1Y row up 1px so y=24 stays blank between the two 3x7 '$' stems
    if debt_1y is not None and debt_1y > 0:
        pct_1y = ((latest_amt - debt_1y) / debt_1y) * 100.0
        _draw_bitmap_text(
            network_stats_bitmap, chart_loading_font, "1Y", 2, 18, STATS_DIM, tight=True
        )
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            _format_debt_trillions(debt_1y, detailed=False),
            15,
            17,
            STATS_WHITE,
            tight=True,
        )
        p1 = _format_compact_pct(pct_1y)
        p1_w, _ = _measure_bitmap_text(chart_loading_font, p1, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            p1,
            62 - p1_w,
            18,
            STATS_RED if pct_1y >= 0 else STATS_GREEN,
            tight=True,
        )

    if debt_5y is not None and debt_5y > 0:
        pct_5y = ((latest_amt - debt_5y) / debt_5y) * 100.0
        _draw_bitmap_text(
            network_stats_bitmap, chart_loading_font, "5Y", 2, 26, STATS_DIM, tight=True
        )
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            _format_debt_trillions(debt_5y, detailed=False),
            15,
            25,
            STATS_WHITE,
            tight=True,
        )
        p5 = _format_compact_pct(pct_5y)
        p5_w, _ = _measure_bitmap_text(chart_loading_font, p5, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            p5,
            62 - p5_w,
            26,
            STATS_RED if pct_5y >= 0 else STATS_GREEN,
            tight=True,
        )


def _parse_gold_yahoo(payload, now_unix=None):
    """Parse spot gold USD and 1Y-4Y historical closes from Yahoo Finance PAXG-USD chart."""
    if not isinstance(payload, dict):
        return None
    chart = payload.get("chart")
    if not isinstance(chart, dict):
        return None
    results = chart.get("result")
    if not isinstance(results, list) or not results or not isinstance(results[0], dict):
        return None
    res = results[0]
    meta = res.get("meta")
    spot = None
    if isinstance(meta, dict):
        try:
            cand = float(meta.get("regularMarketPrice"))
            if cand > 0:
                spot = cand
        except (TypeError, ValueError):
            spot = None

    timestamps = res.get("timestamp")
    indicators = res.get("indicators")
    closes = None
    if isinstance(indicators, dict):
        quote = indicators.get("quote")
        if isinstance(quote, list) and quote and isinstance(quote[0], dict):
            closes = quote[0].get("close")

    history = {}
    if isinstance(timestamps, list) and isinstance(closes, list) and len(timestamps) == len(closes):
        valid = []
        for ts, cl in zip(timestamps, closes):
            try:
                ts_val = int(ts)
                cl_val = float(cl)
            except (TypeError, ValueError):
                continue
            if cl_val > 0:
                valid.append((ts_val, cl_val))
        if valid:
            if spot is None:
                spot = valid[-1][1]
            ref_ts = int(now_unix) if now_unix else valid[-1][0]
            for years_ago in (1, 2, 3, 4):
                target = ref_ts - years_ago * 31557600
                best_diff = None
                best_price = None
                for ts_val, cl_val in valid:
                    diff = abs(ts_val - target)
                    if best_diff is None or diff < best_diff:
                        best_diff = diff
                        best_price = cl_val
                # Accept monthly bar within 45 days of target anniversary
                if best_diff is not None and best_diff <= 45 * 86400 and best_price is not None:
                    history[years_ago] = best_price

    if spot is None or spot <= 0:
        return None
    return (spot, history)


def _parse_gold_coingecko(payload):
    """Extract spot gold USD from CoinGecko pax-gold simple price payload."""
    if not isinstance(payload, dict):
        return None
    paxg = payload.get("pax-gold")
    if not isinstance(paxg, dict):
        return None
    try:
        spot = float(paxg.get("usd"))
    except (TypeError, ValueError):
        return None
    return (spot, {}) if spot > 0 else None


def _parse_gold_coinpaprika(payload):
    """Extract spot gold USD from CoinPaprika paxg-pax-gold ticker payload."""
    if not isinstance(payload, dict):
        return None
    quotes = payload.get("quotes")
    if not isinstance(quotes, dict):
        return None
    usd = quotes.get("USD")
    if not isinstance(usd, dict):
        return None
    try:
        spot = float(usd.get("price"))
    except (TypeError, ValueError):
        return None
    return (spot, {}) if spot > 0 else None


def fetch_gold_stats():
    """Fetch spot gold USD + 1Y-4Y history via Yahoo PAXG-USD with CoinGecko/CoinPaprika fallbacks."""
    now_unix = None
    try:
        now_t = get_local_time_struct()
        if now_t is not None and now_t.tm_year >= 2020:
            now_unix = int(
                time.mktime(
                    (
                        now_t.tm_year,
                        now_t.tm_mon,
                        now_t.tm_mday,
                        now_t.tm_hour,
                        now_t.tm_min,
                        0,
                        0,
                        0,
                        -1,
                    )
                )
            )
    except Exception:
        now_unix = None

    sources = (
        ("Yahoo", GOLD_YAHOO_API_URL, lambda p: _parse_gold_yahoo(p, now_unix)),
        ("CoinGecko", GOLD_COINGECKO_API_URL, _parse_gold_coingecko),
        ("CoinPaprika", GOLD_COINPAPRIKA_API_URL, _parse_gold_coinpaprika),
    )
    for name, url, parser in sources:
        response = None
        try:
            response = matrixportal.network.requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=10,
            )
            if response.status_code != 200:
                continue
            parsed = parser(response.json())
            if parsed is not None:
                return parsed
        except Exception as e:
            timed_print(f"Gold {name} fetch Err:", e)
        finally:
            if response is not None:
                try:
                    response.close()
                except Exception:
                    pass
            gc.collect()
    return None


def update_gold_stats(current_time):
    """Refresh gold spot & historical data every GOLD_REFRESH_INTERVAL seconds."""
    global gold_data, last_gold_fetch
    if not BTC_GOLD_ENABLED and not BTC_GOLD_HISTORY_ENABLED:
        return
    if (
        last_gold_fetch is not None
        and current_time - last_gold_fetch < GOLD_REFRESH_INTERVAL
    ):
        return
    last_gold_fetch = current_time
    fetched = fetch_gold_stats()
    if fetched is not None:
        spot, new_hist = fetched
        # Preserve prior historical closes if a spot-only fallback answered this poll
        if not new_hist and gold_data is not None and gold_data[1]:
            new_hist = gold_data[1]
        gold_data = (spot, new_hist)
        if display_mode in ("btc gold", "btc gold history"):
            render_network_stats(display_mode)


def _supply_stats(block_height):
    """Return (mined_btc, remaining_btc, pct_mined, current_subsidy) from block_height."""
    if block_height is None or block_height <= 0:
        return None
    epoch = block_height // HALVING_INTERVAL
    blocks_into = block_height % HALVING_INTERVAL
    mined = 0.0
    for completed in range(epoch):
        mined += HALVING_INTERVAL * (50.0 / (2 ** completed))
    subsidy = 50.0 / (2 ** epoch)
    mined += (blocks_into + 1) * subsidy
    if mined > 21000000.0:
        mined = 21000000.0
    remaining = max(0.0, 21000000.0 - mined)
    pct = mined / 21000000.0
    return (mined, remaining, pct, subsidy)


def render_btc_gold_screen(btc_price, gold_tuple, block_height=None):
    """Render 1 BTC in troy oz of gold, spot gold USD, and Gold Flippening progress bar."""
    btc_price = _parse_displayed_price_float(btc_price)
    if (
        network_stats_bitmap is None
        or btc_price is None
        or not gold_tuple
        or gold_tuple[0] is None
        or gold_tuple[0] <= 0
    ):
        return
    gold_spot = float(gold_tuple[0])
    ratio_oz = btc_price / gold_spot
    supply = _supply_stats(block_height)
    mined_btc = supply[0] if supply is not None else 19950000.0
    gold_mcap = gold_spot * GOLD_TOTAL_TROY_OZ
    flip_ratio = (float(btc_price) * mined_btc) / gold_mcap if gold_mcap > 0 else 0.0

    network_stats_bitmap.fill(0)
    _draw_macro_icon(network_stats_bitmap, "gold_bars", 2, 1)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "BTC/GOLD", 13, 1, STATS_AMBER, tight=True
    )

    oz_text = "{:.0f}".format(ratio_oz) if ratio_oz >= 100.0 else "{:.1f}".format(ratio_oz)
    oz_w, _ = _measure_bitmap_text(chart_header_font, oz_text, tight=True)
    unit_w, _ = _measure_bitmap_text(chart_loading_font, "OZ", tight=True)
    start_x = max(1, (64 - (oz_w + 3 + unit_w)) // 2)
    _draw_bitmap_text(
        network_stats_bitmap, chart_header_font, oz_text, start_x, 9, STATS_WHITE, tight=True
    )
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        "OZ",
        start_x + oz_w + 3,
        10,
        STATS_AMBER,
        tight=True,
    )

    au_text = (
        "AU ${:,.0f}".format(gold_spot)
        if gold_spot < 10000.0
        else "AU ${:.1f}K".format(gold_spot / 1000.0)
    )
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, au_text, 2, 17, STATS_AMBER, tight=True
    )
    flip_pct = flip_ratio * 100.0
    flip_text = "{:.0f}%".format(flip_pct) if flip_pct >= 100.0 else "{:.1f}%".format(flip_pct)
    flip_w, _ = _measure_bitmap_text(chart_loading_font, flip_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        flip_text,
        62 - flip_w,
        18,
        STATS_ORANGE,
        tight=True,
    )

    _draw_progress_bar(
        network_stats_bitmap, 2, 25, 60, 6, flip_ratio, STATS_ORANGE, STATS_DIM
    )


def _parse_historical_btc_price(payload):
    """Extract USD price from mempool.space /api/v1/historical-price payload."""
    if not isinstance(payload, dict):
        return None
    prices = payload.get("prices")
    if not isinstance(prices, list) or not prices or not isinstance(prices[0], dict):
        return None
    try:
        val = float(prices[0].get("USD"))
    except (TypeError, ValueError):
        return None
    return val if val > 0 else None


def fetch_btc_historical_prices():
    """Fetch On-This-Day BTC USD prices for 1Y, 2Y, 3Y, and 4Y ago from mempool.space."""
    now_t = get_local_time_struct()
    if now_t is None or now_t.tm_year < 2020:
        return None
    results = {}
    for years_ago in (1, 2, 3, 4):
        target_year = now_t.tm_year - years_ago
        day = now_t.tm_mday
        if now_t.tm_mon == 2 and day == 29:
            is_leap = (target_year % 4 == 0 and target_year % 100 != 0) or (
                target_year % 400 == 0
            )
            if not is_leap:
                day = 28
        try:
            ts = int(time.mktime((target_year, now_t.tm_mon, day, 12, 0, 0, 0, 0, -1)))
        except Exception:
            continue
        url = "{}{}".format(BTC_HISTORICAL_PRICE_API_URL, ts)
        response = None
        try:
            response = matrixportal.network.requests.get(url, timeout=10)
            if response.status_code != 200:
                continue
            price = _parse_historical_btc_price(response.json())
            if price is not None:
                date_label = "{} {}".format(MONTH_ABBR[now_t.tm_mon], target_year)
                results[years_ago] = (price, date_label)
        except Exception as e:
            timed_print(f"BTC {years_ago}Y history Err:", e)
        finally:
            if response is not None:
                try:
                    response.close()
                except Exception:
                    pass
    return results if results else None


def update_btc_historical_prices(current_time):
    """Refresh 1Y-4Y historical BTC prices every BTC_PRICE_HISTORY_REFRESH_INTERVAL seconds."""
    global btc_historical_prices, last_btc_history_price_fetch
    if (
        not BTC_PRICE_HISTORY_ENABLED
        and not BTC_GOLD_HISTORY_ENABLED
        and not SATS_USD_ENABLED
    ):
        return
    if (
        last_btc_history_price_fetch is not None
        and current_time - last_btc_history_price_fetch < BTC_PRICE_HISTORY_REFRESH_INTERVAL
    ):
        return
    last_btc_history_price_fetch = current_time
    fetched = fetch_btc_historical_prices()
    if fetched is not None:
        btc_historical_prices = fetched
        if display_mode in ("btc history table", "btc gold history", "sats usd"):
            render_network_stats(display_mode)


def _format_table_price(price_usd, with_dollar=False):
    """Format compact price for 4x6-lean tables ('89K', '$17.1K', '1.2M')."""
    prefix = "$" if with_dollar else ""
    if price_usd >= 1000000.0:
        return "{}{:.1f}M".format(prefix, price_usd / 1000000.0)
    if price_usd >= 100000.0:
        return "{}{:.0f}K".format(prefix, price_usd / 1000.0)
    if price_usd >= 1000.0:
        if with_dollar:
            return "{}{:.1f}K".format(prefix, price_usd / 1000.0)
        return "{}{:.0f}K".format(prefix, price_usd / 1000.0)
    return "{}{:.0f}".format(prefix, price_usd)


def render_btc_price_history_screen(btc_price, hist_dict):
    """Render 4-row 1Y-4Y Historical BTC price & return table."""
    btc_price = _parse_displayed_price_float(btc_price)
    if network_stats_bitmap is None or btc_price is None or not hist_dict:
        return
    network_stats_bitmap.fill(0)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "BTC HISTORY", 2, 1, STATS_ORANGE, tight=True
    )
    usd_w, _ = _measure_bitmap_text(chart_loading_font, "USD", tight=True)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "USD", 62 - usd_w, 1, STATS_DIM, tight=True
    )

    row_y = 7
    for years_ago in (1, 2, 3, 4):
        entry = hist_dict.get(years_ago)
        if not entry or entry[0] is None or entry[0] <= 0:
            row_y += 6
            continue
        old_price = float(entry[0])
        pct = ((float(btc_price) - old_price) / old_price) * 100.0
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            "{}Y".format(years_ago),
            2,
            row_y,
            STATS_DIM,
            tight=True,
        )
        p_txt = _format_table_price(old_price, with_dollar=False)
        p_w, _ = _measure_bitmap_text(chart_loading_font, p_txt, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            p_txt,
            31 - p_w,
            row_y,
            STATS_WHITE,
            tight=True,
        )
        pct_txt = _format_compact_pct(pct)
        pct_w, _ = _measure_bitmap_text(chart_loading_font, pct_txt, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            pct_txt,
            62 - pct_w,
            row_y,
            STATS_GREEN if pct >= 0 else STATS_RED,
            tight=True,
        )
        row_y += 6


def _available_btc_gold_history_years(hist_btc, gold_tuple):
    """Return tuple of timeframes (preferring 4Y first) that have both BTC and Gold history."""
    if not hist_btc or not gold_tuple or not gold_tuple[1]:
        return ()
    gold_hist = gold_tuple[1]
    avail = []
    for yr in (4, 1, 2, 3):
        b_entry = hist_btc.get(yr)
        g_price = gold_hist.get(yr)
        if b_entry and b_entry[0] and b_entry[0] > 0 and g_price and g_price > 0:
            avail.append(yr)
    return tuple(avail)


def render_btc_gold_history_screen(btc_price, hist_btc, gold_tuple, years_ago):
    """Render cycling BTC vs Gold historical comparison card for the given years_ago."""
    btc_price = _parse_displayed_price_float(btc_price)
    if (
        network_stats_bitmap is None
        or btc_price is None
        or not hist_btc
        or not gold_tuple
        or gold_tuple[0] is None
        or gold_tuple[0] <= 0
        or not gold_tuple[1]
    ):
        return
    b_entry = hist_btc.get(years_ago)
    gold_old = gold_tuple[1].get(years_ago)
    if not b_entry or b_entry[0] is None or b_entry[0] <= 0 or gold_old is None or gold_old <= 0:
        return
    btc_old, date_label = float(b_entry[0]), b_entry[1]
    gold_spot = float(gold_tuple[0])
    btc_pct = ((float(btc_price) - btc_old) / btc_old) * 100.0
    gold_pct = ((gold_spot - float(gold_old)) / float(gold_old)) * 100.0

    network_stats_bitmap.fill(0)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        "{}Y AGO".format(years_ago),
        2,
        1,
        STATS_ORANGE,
        tight=True,
    )
    dt_w, _ = _measure_bitmap_text(chart_loading_font, date_label, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, date_label, 62 - dt_w, 1, STATS_DIM, tight=True
    )
    for col in range(2, 62):
        network_stats_bitmap[col, 7] = STATS_DIM

    # BTC row (Opt 2: 7x7 orange coin + white B)
    _draw_macro_icon(network_stats_bitmap, "btc_coin", 2, 9)
    btc_txt = _format_table_price(btc_old, with_dollar=True)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, btc_txt, 11, 9, STATS_WHITE, tight=True
    )
    bp_txt = _format_compact_pct(btc_pct)
    bp_w, _ = _measure_bitmap_text(chart_loading_font, bp_txt, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        bp_txt,
        62 - bp_w,
        10,
        STATS_GREEN if btc_pct >= 0 else STATS_RED,
        tight=True,
    )

    # Gold row (matching 7x6 stacked bullion bars)
    _draw_macro_icon(network_stats_bitmap, "gold_bars_7", 2, 18)
    gold_txt = (
        "${:,.0f}".format(gold_old)
        if gold_old < 10000.0
        else "${:.1f}K".format(gold_old / 1000.0)
    )
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, gold_txt, 11, 17, STATS_WHITE, tight=True
    )
    gp_txt = _format_compact_pct(gold_pct)
    gp_w, _ = _measure_bitmap_text(chart_loading_font, gp_txt, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        gp_txt,
        62 - gp_w,
        18,
        STATS_AMBER if gold_pct >= 0 else STATS_RED,
        tight=True,
    )

    spread = btc_pct - gold_pct
    if spread >= 0:
        foot = "BTC {} VS AU".format(_format_compact_pct(spread))
        foot_color = STATS_CYAN
    else:
        foot = "AU {} VS BTC".format(_format_compact_pct(-spread))
        foot_color = STATS_AMBER
    foot_w, _ = _measure_bitmap_text(chart_loading_font, foot, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        foot,
        max(1, (64 - foot_w) // 2),
        26,
        foot_color,
        tight=True,
    )


def render_supply_screen(block_height):
    """Render 21M Bitcoin Supply Scarcity (% mined, remaining BTC, and block subsidy)."""
    stats = _supply_stats(block_height)
    if network_stats_bitmap is None or stats is None:
        return
    mined_btc, remaining_btc, pct_mined, subsidy = stats
    network_stats_bitmap.fill(0)

    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "21M SUPPLY", 2, 1, STATS_ORANGE, tight=True
    )
    pct_txt = "{:.1f}%".format(pct_mined * 100.0)
    pct_w, _ = _measure_bitmap_text(chart_loading_font, pct_txt, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, pct_txt, 62 - pct_w, 1, STATS_WHITE, tight=True
    )

    mined_txt = "{:.2f}M".format(mined_btc / 1000000.0)
    mined_w, _ = _measure_bitmap_text(chart_header_font, mined_txt, tight=True)
    unit_w, _ = _measure_bitmap_text(chart_loading_font, "BTC", tight=True)
    start_x = max(1, (64 - (mined_w + 3 + unit_w)) // 2)
    _draw_bitmap_text(
        network_stats_bitmap, chart_header_font, mined_txt, start_x, 9, STATS_WHITE, tight=True
    )
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        "BTC",
        start_x + mined_w + 3,
        10,
        STATS_ORANGE,
        tight=True,
    )

    _draw_progress_bar(
        network_stats_bitmap, 2, 18, 60, 6, pct_mined, STATS_ORANGE, STATS_DIM
    )

    if remaining_btc >= 1000000.0:
        rem_txt = "{:.2f}M LEFT".format(remaining_btc / 1000000.0)
    elif remaining_btc >= 1000.0:
        rem_txt = "{:.0f}K LEFT".format(remaining_btc / 1000.0)
    else:
        rem_txt = "{:.0f} LEFT".format(remaining_btc)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, rem_txt, 2, 26, STATS_CYAN, tight=True
    )
    sub_txt = "{:.3f}".format(subsidy) if subsidy < 10.0 else "{:.1f}".format(subsidy)
    sub_w, _ = _measure_bitmap_text(chart_loading_font, sub_txt, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, sub_txt, 62 - sub_w, 26, STATS_AMBER, tight=True
    )


def render_sats_usd_screen(btc_price, hist_btc=None):
    """Render Sats per $1 USD today plus optional 1Y and 4Y purchasing-power comparison."""
    btc_price = _parse_displayed_price_float(btc_price)
    if network_stats_bitmap is None or btc_price is None:
        return
    sats_now = int(round(100000000.0 / btc_price))
    network_stats_bitmap.fill(0)

    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "SATS / USD", 2, 1, STATS_ORANGE, tight=True
    )
    one_w, _ = _measure_bitmap_text(chart_loading_font, "$1", tight=True)
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "$1", 62 - one_w, 0, STATS_DIM, tight=True
    )

    num_txt = (
        "{:,}".format(sats_now)
        if sats_now < 100000
        else "{:.0f}K".format(sats_now / 1000.0)
    )
    num_w, _ = _measure_bitmap_text(chart_header_font, num_txt, tight=True)
    unit_w, _ = _measure_bitmap_text(chart_loading_font, "SATS", tight=True)
    start_x = max(1, (64 - (num_w + 3 + unit_w)) // 2)
    hero_y = 9 if hist_btc else 13
    _draw_bitmap_text(
        network_stats_bitmap, chart_header_font, num_txt, start_x, hero_y, STATS_WHITE, tight=True
    )
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        "SATS",
        start_x + num_w + 3,
        hero_y + 1,
        STATS_AMBER,
        tight=True,
    )

    if hist_btc:
        for years_ago, row_y in ((1, 19), (4, 26)):
            entry = hist_btc.get(years_ago)
            if not entry or entry[0] is None or entry[0] <= 0:
                continue
            sats_then = int(round(100000000.0 / float(entry[0])))
            if sats_then <= 0:
                continue
            pct = ((sats_now - sats_then) / float(sats_then)) * 100.0
            _draw_bitmap_text(
                network_stats_bitmap,
                chart_loading_font,
                "{}Y".format(years_ago),
                2,
                row_y,
                STATS_DIM,
                tight=True,
            )
            then_txt = (
                "{:,}".format(sats_then)
                if sats_then < 100000
                else "{:.0f}K".format(sats_then / 1000.0)
            )
            _draw_bitmap_text(
                network_stats_bitmap, chart_loading_font, then_txt, 14, row_y, STATS_CYAN, tight=True
            )
            pct_txt = _format_compact_pct(pct)
            pct_w, _ = _measure_bitmap_text(chart_loading_font, pct_txt, tight=True)
            _draw_bitmap_text(
                network_stats_bitmap,
                chart_loading_font,
                pct_txt,
                62 - pct_w,
                row_y,
                STATS_GREEN if pct >= 0 else STATS_RED,
                tight=True,
            )


_OBITUARY_CHAR_MAP = (
    ("\u2018", "'"),
    ("\u2019", "'"),
    ("\u201c", '"'),
    ("\u201d", '"'),
    ("\u2014", " - "),
    ("\u2013", "-"),
    ("\u2026", "..."),
    ("\u00a0", " "),
    ("\u00a3", "GBP "),
    ("\u20ac", "EUR "),
    ("\u00a5", "JPY "),
    ("\u00df", "SS"),
)

_OBITUARY_LATIN_FOLD = (
    ("A", "\u00c0\u00c1\u00c2\u00c3\u00c4\u00c5\u00e0\u00e1\u00e2\u00e3\u00e4\u00e5"),
    ("C", "\u00c7\u00e7"),
    ("E", "\u00c8\u00c9\u00ca\u00cb\u00e8\u00e9\u00ea\u00eb"),
    ("I", "\u00cc\u00cd\u00ce\u00cf\u00ec\u00ed\u00ee\u00ef"),
    ("N", "\u00d1\u00f1"),
    ("O", "\u00d2\u00d3\u00d4\u00d5\u00d6\u00d8\u00f2\u00f3\u00f4\u00f5\u00f6\u00f8"),
    ("U", "\u00d9\u00da\u00db\u00dc\u00f9\u00fa\u00fb\u00fc"),
    ("Y", "\u00dd\u00fd\u00ff"),
)


def _normalize_obituary_text(text):
    """Normalize smart punctuation, fold accents, and uppercase for 4x6-lean.bdf."""
    if not text or not isinstance(text, str):
        return ""
    out = text
    for src, dst in _OBITUARY_CHAR_MAP:
        if src in out:
            out = out.replace(src, dst)
    chars = []
    for ch in out:
        code = ord(ch)
        if 32 <= code <= 126:
            chars.append(ch)
        else:
            mapped = None
            for ascii_ch, group in _OBITUARY_LATIN_FOLD:
                if ch in group:
                    mapped = ascii_ch
                    break
            if mapped is not None:
                chars.append(mapped)
    collapsed = " ".join("".join(chars).upper().split())
    if len(collapsed) >= 2 and collapsed[0] == '"' and collapsed[-1] == '"':
        collapsed = collapsed[1:-1].strip()
    return collapsed


def _format_obituary_date(iso_date):
    """Convert YYYY-MM-DD into 'MON DD YYYY' (e.g. 'DEC 04 2013')."""
    if not iso_date or not isinstance(iso_date, str):
        return ""
    parts = iso_date.strip().split("T")[0].split("-")
    if len(parts) < 3:
        return ""
    try:
        year = int(parts[0])
        month = int(parts[1])
        day = int(parts[2])
    except ValueError:
        return ""
    if not (1 <= month <= 12 and 1 <= day <= 31 and year >= 2009):
        return ""
    return "{} {:02d} {:04d}".format(MONTH_ABBR[month], day, year)


def _format_obituary_price(price_usd):
    """Format historic BTC price on obituary date for 5x8-lean hero display."""
    price = float(price_usd)
    if price < 10.0:
        return "${:.2f}".format(price)
    if price < 1000.0:
        return "${:.0f}".format(price)
    if price >= 1000000.0:
        return "${:.2f}M".format(price / 1000000.0)
    return "${:,.0f}".format(price)


def _select_obituary_ticker_text(record):
    """Smart Hybrid selector: full quote if <= OBITUARY_QUOTE_MAX_CHARS, else title."""
    if not record:
        return ""
    title = record[3]
    quote = record[4]
    if quote and len(quote) <= OBITUARY_QUOTE_MAX_CHARS:
        return quote
    if title:
        return title
    if quote:
        return quote[:OBITUARY_QUOTE_MAX_CHARS].rstrip()
    return ""


def _obituary_ticker_segments(record):
    """Return colored (text, palette_index) segments for the scrolling ticker band."""
    if not record:
        return ()
    publisher = record[2]
    body = _select_obituary_ticker_text(record)
    if publisher and body:
        return ((publisher + ": ", STATS_AMBER), ('"' + body + '"', STATS_WHITE))
    if body:
        return (('"' + body + '"', STATS_WHITE),)
    if publisher:
        return ((publisher, STATS_AMBER),)
    return ()


def _measure_obituary_ticker_width(segments):
    """Measure tight pixel width of obituary ticker segments in chart_loading_font."""
    if chart_loading_font is None or not segments:
        return 0
    total_w = 0
    for seg_text, _ in segments:
        for ch in seg_text:
            glyph = chart_loading_font.get_glyph(ord(ch))
            if glyph is None:
                continue
            total_w += 2 if ch == " " else glyph.width + 1
    return total_w


def _obituary_screen_duration(record):
    """Compute display duration (s) for the active obituary screen."""
    if not OBITUARY_QUOTE_TICKER_ENABLED or record is None:
        return max(int(OBITUARY_SHOW_FOR), 1)
    segments = _obituary_ticker_segments(record)
    strip_w = _measure_obituary_ticker_width(segments)
    speed = conf_display_ticker_speed if conf_display_ticker_speed > 0 else 0.03
    raw = OBITUARY_TICKER_PAUSE + (strip_w + OBITUARY_TICKER_TAIL_PX) * speed + 0.4
    return min(float(OBITUARY_TICKER_MAX_DURATION), max(5.0, raw))


def _truncate_obituary_static_text(font, text, max_width=60):
    """Truncate static publisher label with '...' so it fits centered on 64px."""
    if not text or font is None:
        return ""
    w, _ = _measure_bitmap_text(font, text, tight=True)
    if w <= max_width:
        return text
    ellipsis = "..."
    ew, _ = _measure_bitmap_text(font, ellipsis, tight=True)
    if ew >= max_width:
        return ""
    trimmed = text
    while trimmed:
        trimmed = trimmed[:-1].rstrip()
        tw, _ = _measure_bitmap_text(font, trimmed + ellipsis, tight=True)
        if tw <= max_width:
            return trimmed + ellipsis
    return ""


def _parse_obituary_year_counts(payload):
    """Parse bitcoindeaths.com stats JSON -> {year: count} dict for chronological IDs."""
    if not isinstance(payload, dict):
        return None
    by_year = payload.get("obituariesByYear")
    if not isinstance(by_year, dict):
        return None
    counts = {}
    for year_key, raw_count in by_year.items():
        if isinstance(raw_count, bool):
            continue
        try:
            year_int = int(year_key)
            count_int = int(raw_count)
        except (ValueError, TypeError):
            continue
        if year_int >= OBITUARY_FIRST_YEAR and count_int > 0:
            counts[year_int] = count_int
    return counts if counts else None


def _parse_obituary_bitcoindeaths(payload, start_num=None, step=1):
    """Parse bitcoindeaths.com /api/obituaries payload -> (total_count, records)."""
    if not isinstance(payload, dict):
        return None
    raw_records = payload.get("records")
    if not isinstance(raw_records, list) or not raw_records:
        return None
    total_raw = payload.get("totalObituaries")
    if total_raw is None or isinstance(total_raw, bool):
        total_raw = payload.get("matched") or len(raw_records)
    try:
        total = max(int(total_raw), len(raw_records))
    except (ValueError, TypeError):
        total = len(raw_records)
    parsed = []
    for idx, item in enumerate(raw_records):
        if not isinstance(item, dict):
            continue
        iso_date = item.get("statementDate") or item.get("archiveRecordDate") or ""
        date_label = _format_obituary_date(iso_date)
        price_raw = item.get("bitcoinPriceUsd")
        if not date_label or price_raw is None or isinstance(price_raw, bool):
            continue
        try:
            price_usd = float(price_raw)
        except (ValueError, TypeError):
            continue
        if price_usd < 0:
            continue
        publisher = _normalize_obituary_text(
            item.get("publication") or item.get("person") or ""
        )
        title = _normalize_obituary_text(item.get("title") or "")
        quote = _normalize_obituary_text(item.get("quote") or "")
        if not (publisher or title or quote):
            continue
        obit_num = None
        if start_num is not None:
            candidate_num = start_num + idx * step
            if 1 <= candidate_num <= total:
                obit_num = candidate_num
        parsed.append((date_label, price_usd, publisher, title, quote, obit_num))
    if not parsed:
        return None
    total = max(total, len(parsed))
    return (total, parsed)


def _parse_obituary_bitcoinsdead(payload):
    """Parse bitcoinsdead.com /api/stats fallback payload -> (total_count, records)."""
    if not isinstance(payload, dict):
        return None
    total_raw = payload.get("count")
    try:
        total = (
            int(total_raw)
            if total_raw is not None and not isinstance(total_raw, bool)
            else 0
        )
    except (ValueError, TypeError):
        total = 0
    # Order ranked entries before biggestComeback so dedup keeps known IDs
    candidates = []
    latest_entry = payload.get("latest")
    if isinstance(latest_entry, dict):
        candidates.append((latest_entry, total if total > 0 else None))
    recent = payload.get("recent")
    if isinstance(recent, list):
        for idx, entry in enumerate(recent):
            if isinstance(entry, dict):
                rank = (total - idx) if (total > 0 and (total - idx) >= 1) else None
                candidates.append((entry, rank))
    first_entry = payload.get("first")
    if isinstance(first_entry, dict):
        candidates.append((first_entry, 1))
    comeback_entry = payload.get("biggestComeback")
    if isinstance(comeback_entry, dict):
        candidates.append((comeback_entry, None))
    parsed = []
    seen = set()
    for item, rank in candidates:
        date_label = _format_obituary_date(item.get("date") or "")
        price_raw = item.get("priceAtDeathUsd")
        if not date_label or price_raw is None or isinstance(price_raw, bool):
            continue
        try:
            price_usd = float(price_raw)
        except (ValueError, TypeError):
            continue
        if price_usd < 0:
            continue
        publisher = _normalize_obituary_text(
            item.get("publication") or item.get("author") or ""
        )
        title = _normalize_obituary_text(item.get("headline") or "")
        if not (publisher or title):
            continue
        dedup_key = (date_label, publisher, title)
        if dedup_key in seen:
            continue
        seen.add(dedup_key)
        parsed.append((date_label, price_usd, publisher, title, "", rank))
    if not parsed:
        return None
    total = max(total, len(parsed))
    return (total, parsed)


def fetch_obituary_batch():
    """Fetch a small random-year batch of Bitcoin obituaries (primary + fallback)."""
    global obituary_year_counts

    def _fetch_json(url):
        response = None
        try:
            response = matrixportal.network.requests.get(url, timeout=10)
            if response.status_code != 200:
                timed_print("Obituary bad status:", response.status_code)
                return None
            return response.json()
        except (OSError, ValueError, KeyError, TypeError) as e:
            timed_print("Obituary Err:", e)
            return None
        finally:
            if response is not None:
                try:
                    response.close()
                except Exception:
                    pass

    # Fetch lightweight per-year counts (~3.4 KB) so every obituary gets its exact #N/total ID
    stats_counts = _parse_obituary_year_counts(_fetch_json(OBITUARY_STATS_URL))
    if stats_counts is not None:
        obituary_year_counts = stats_counts

    if obituary_year_counts:
        valid_years = sorted(obituary_year_counts.keys())
        year = valid_years[random.randint(0, len(valid_years) - 1)]
    else:
        try:
            cur_year = get_local_time_struct().tm_year
        except Exception:
            cur_year = 2026
        max_year = cur_year if cur_year >= 2024 else 2026
        if max_year < OBITUARY_FIRST_YEAR:
            max_year = OBITUARY_FIRST_YEAR
        year = random.randint(OBITUARY_FIRST_YEAR, max_year)

    sort_order = "newest" if random.randint(0, 1) == 0 else "oldest"
    year_url = "{}?year={}&sort={}&limit=10".format(
        OBITUARY_API_URL, year, sort_order
    )
    year_payload = _fetch_json(year_url)
    if isinstance(year_payload, dict):
        start_num = None
        step = -1 if sort_order == "newest" else 1
        if obituary_year_counts and year in obituary_year_counts:
            prior = sum(c for y, c in obituary_year_counts.items() if y < year)
            if sort_order == "oldest":
                start_num = prior + 1
            else:
                matched_raw = year_payload.get("matched")
                try:
                    year_len = (
                        int(matched_raw)
                        if matched_raw is not None and not isinstance(matched_raw, bool)
                        else obituary_year_counts[year]
                    )
                except (ValueError, TypeError):
                    year_len = obituary_year_counts[year]
                start_num = prior + year_len
        parsed = _parse_obituary_bitcoindeaths(year_payload, start_num=start_num, step=step)
        if parsed is not None:
            return parsed

    # Retry without year filter if the sampled year returned empty
    latest_url = "{}?sort=newest&limit=10".format(OBITUARY_API_URL)
    latest_payload = _fetch_json(latest_url)
    if isinstance(latest_payload, dict):
        total_raw = latest_payload.get("totalObituaries")
        try:
            latest_start = (
                int(total_raw)
                if total_raw is not None and not isinstance(total_raw, bool)
                else None
            )
        except (ValueError, TypeError):
            latest_start = None
        parsed = _parse_obituary_bitcoindeaths(latest_payload, start_num=latest_start, step=-1)
        if parsed is not None:
            return parsed

    # Fallback to bitcoinsdead.com/api/stats
    return _parse_obituary_bitcoinsdead(_fetch_json(OBITUARY_FALLBACK_API_URL))


def _pick_next_obituary():
    """Randomly pick one obituary from obituary_pool, avoiding immediate repeat."""
    global obituary_active, obituary_ticker_last_x
    if not obituary_pool:
        return None
    if len(obituary_pool) == 1:
        obituary_active = obituary_pool[0]
    else:
        candidates = [rec for rec in obituary_pool if rec != obituary_active]
        if not candidates:
            candidates = obituary_pool
        obituary_active = candidates[random.randint(0, len(candidates) - 1)]
    obituary_ticker_last_x = None
    return obituary_active


def update_obituary_data(current_time):
    """Refresh Bitcoin Obituaries batch on boot, every 6h, or once a batch is exhausted."""
    global obituary_total, obituary_pool, obituary_shown_count, last_obituary_fetch
    if not OBITUARY_ENABLED:
        return
    batch_exhausted = (
        len(obituary_pool) > 0
        and obituary_shown_count >= len(obituary_pool)
        and last_obituary_fetch is not None
        and (current_time - last_obituary_fetch) >= OBITUARY_MIN_BATCH_REFRESH
    )
    due = (
        last_obituary_fetch is None
        or (current_time - last_obituary_fetch) >= OBITUARY_REFRESH_INTERVAL
        or batch_exhausted
    )
    if not due:
        return
    fetched = fetch_obituary_batch()
    last_obituary_fetch = current_time
    if fetched is not None:
        total, records = fetched
        obituary_total = total
        obituary_pool = records
        obituary_shown_count = 0
        if obituary_active is None:
            _pick_next_obituary()
        timed_print(
            "Bitcoin Obituaries: total=#{} batch={}".format(
                obituary_total, len(obituary_pool)
            )
        )


def _draw_obituary_ticker_band(bitmap, segments, scroll_x):
    """Draw only visible glyphs of the obituary quote ticker into rows y=16..22."""
    if bitmap is None or chart_loading_font is None:
        return
    band = bytearray(64 * 7)
    if segments:
        cursor = scroll_x
        # Fixed text_top=-5 keeps caps on y=17..21, '$' on y=16..22, ',' descender on y=22
        done = False
        for seg_text, color_index in segments:
            if done:
                break
            for ch in seg_text:
                glyph = chart_loading_font.get_glyph(ord(ch))
                if glyph is None:
                    continue
                advance = 2 if ch == " " else glyph.width + 1
                if cursor >= 64:
                    done = True
                    break
                if cursor + glyph.width > 0:
                    glyph_y = 1 + (-glyph.height - glyph.dy + 5)
                    trim_tall_plus = ch == "+" and glyph.width == 3 and glyph.height == 5
                    for row in range(glyph.height):
                        if trim_tall_plus and (row == 0 or row == 4):
                            continue
                        by = glyph_y + row
                        if 0 <= by < 7:
                            row_off = by * 64
                            for column in range(glyph.width):
                                if glyph.bitmap[column, row]:
                                    px = cursor + column
                                    if 0 <= px < 64:
                                        band[row_off + px] = color_index
                cursor += advance
    for row in range(7):
        py = 16 + row
        row_off = row * 64
        for col in range(64):
            bitmap[col, py] = band[row_off + col]


def render_obituary_screen(record, total_count=None):
    """Render Bitcoin Obituary screen with secular headstone, price, and quote/publisher."""
    global obituary_ticker_last_x
    if network_stats_bitmap is None or record is None:
        return
    network_stats_bitmap.fill(0)
    date_label = record[0]
    price_usd = record[1]
    publisher = record[2]
    obit_num = record[5] if len(record) > 5 else None

    # Row 1 (y=1..5): OBIT #N/total when ID known; OBITUARIES: total fallback otherwise
    has_total = total_count is not None and total_count > 0
    has_id = obit_num is not None and obit_num > 0 and has_total
    if has_id:
        _draw_bitmap_text(
            network_stats_bitmap, chart_loading_font, "OBIT", 2, 1, STATS_WHITE, tight=True
        )
        id_str = str(int(obit_num))
        total_suffix = "/" + str(int(total_count))
        id_w, _ = _measure_bitmap_text(chart_loading_font, id_str, tight=True)
        suffix_w, _ = _measure_bitmap_text(chart_loading_font, total_suffix, tight=True)
        start_x = max(18, 62 - (5 + 1 + id_w + 1 + suffix_w))
        _draw_macro_icon(network_stats_bitmap, "obituary_hash", start_x, 1)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            id_str,
            start_x + 6,
            1,
            STATS_RED,
            tight=True,
        )
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            total_suffix,
            start_x + 6 + id_w + 1,
            1,
            STATS_DIM,
            tight=True,
        )
    elif has_total:
        _draw_bitmap_text(
            network_stats_bitmap, chart_loading_font, "OBITUARIES:", 2, 1, STATS_WHITE, tight=True
        )
        num_str = str(int(total_count))
        num_w, _ = _measure_bitmap_text(chart_loading_font, num_str, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            num_str,
            max(40, 62 - num_w),
            1,
            STATS_RED,
            tight=True,
        )
    else:
        _draw_bitmap_text(
            network_stats_bitmap, chart_loading_font, "OBITUARY", 2, 1, STATS_WHITE, tight=True
        )

    # Row 2 (y=8..15): Centered 5x8 orange hero price on obituary date
    price_txt = _format_obituary_price(price_usd)
    pw, _ = _measure_bitmap_text(chart_header_font, price_txt, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_header_font,
        price_txt,
        max(1, (64 - pw) // 2),
        8,
        STATS_ORANGE,
        tight=True,
    )

    # Row 3 (y=16..22): Scrolling quote/headline ticker (default) or static publisher
    if OBITUARY_QUOTE_TICKER_ENABLED:
        segments = _obituary_ticker_segments(record)
        _draw_obituary_ticker_band(network_stats_bitmap, segments, 2)
        obituary_ticker_last_x = 2
    else:
        pub_txt = _truncate_obituary_static_text(
            chart_loading_font, publisher or "UNKNOWN", max_width=60
        )
        if pub_txt:
            pub_w, _ = _measure_bitmap_text(chart_loading_font, pub_txt, tight=True)
            _draw_bitmap_text(
                network_stats_bitmap,
                chart_loading_font,
                pub_txt,
                max(1, (64 - pub_w) // 2),
                17,
                STATS_WHITE,
                tight=True,
            )
        obituary_ticker_last_x = None

    # Row 4 (y=24..30): Secular 9x7 headstone + cyan date centered together
    dw, _ = _measure_bitmap_text(chart_loading_font, date_label, tight=True)
    pair_w = 9 + 3 + dw
    sx = max(1, (64 - pair_w) // 2)
    _draw_macro_icon(network_stats_bitmap, "obituary_stone", sx, 24)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        date_label,
        sx + 12,
        25,
        STATS_CYAN,
        tight=True,
    )


def step_obituary_ticker(current_time):
    """Advance the obituary quote ticker band (y=16..22) smoothly without blocking."""
    global obituary_ticker_last_x
    if (
        not OBITUARY_QUOTE_TICKER_ENABLED
        or display_mode != "obituaries"
        or obituary_active is None
        or network_stats_bitmap is None
    ):
        return False
    elapsed = current_time - display_mode_started
    if elapsed < OBITUARY_TICKER_PAUSE:
        target_x = 2
    else:
        speed = conf_display_ticker_speed if conf_display_ticker_speed > 0 else 0.03
        target_x = 2 - int((elapsed - OBITUARY_TICKER_PAUSE) / speed)
    if target_x == obituary_ticker_last_x:
        return False
    _draw_obituary_ticker_band(
        network_stats_bitmap, _obituary_ticker_segments(obituary_active), target_x
    )
    obituary_ticker_last_x = target_x
    return True


ZAP_ASCII_FOLD_TABLE = (
    ("ÀÁÂÃÄÅĀĂĄàáâãäåāăą", "A"),
    ("Ææ", "AE"),
    ("ÇĆĈĊČçćĉċč", "C"),
    ("ÐĎĐðďđ", "D"),
    ("ÈÉÊËĒĔĖĘĚèéêëēĕėęě", "E"),
    ("ĜĞĠĢĝğġģ", "G"),
    ("ĤĦĥħ", "H"),
    ("ÌÍÎÏĨĪĬĮİìíîïĩīĭįı", "I"),
    ("Ĵĵ", "J"),
    ("Ķķ", "K"),
    ("ĹĻĽĿŁĺļľŀł", "L"),
    ("ÑŃŅŇñńņň", "N"),
    ("ÒÓÔÕÖØŌŎŐòóôõöøōŏő", "O"),
    ("Œœ", "OE"),
    ("ŔŖŘŕŗř", "R"),
    ("ŚŜŞŠśŝşš", "S"),
    ("ßẞ", "SS"),
    ("ŢŤŦţťŧ", "T"),
    ("ÙÚÛÜŨŪŬŮŰŲùúûüũūŭůűų", "U"),
    ("Ŵŵ", "W"),
    ("ÝŸŶýÿŷ", "Y"),
    ("ŹŻŽźżž", "Z"),
    ("‘’‚‛", "'"),
    ("“”„‟", '"'),
    ("–—−‐‑", "-"),
    ("·•\u00a0", " "),
)


def _fold_zap_char(ch):
    """Map accented Latin/fullwidth/typographic chars to ASCII without unicodedata."""
    code = ord(ch)
    if 32 <= code <= 126:
        return ch.upper()
    if 0xFF01 <= code <= 0xFF5E:
        return chr(code - 0xFEE0).upper()
    for chars, replacement in ZAP_ASCII_FOLD_TABLE:
        if ch in chars:
            return replacement
    return ""


def _has_ascii_alnum(text):
    """Return True if sanitized uppercase text contains at least one ASCII letter/digit."""
    for ch in text:
        if ("A" <= ch <= "Z") or ("0" <= ch <= "9"):
            return True
    return False


def _sanitize_zap_label(text, max_chars=24):
    """Fold Latin diacritics, strip unsupported non-ASCII, and normalize for BDF display."""
    if text is None:
        return ""
    raw = str(text)
    out = []
    prev_space = True
    for ch in raw:
        mapped = _fold_zap_char(ch)
        if not mapped:
            continue
        for out_ch in mapped:
            if out_ch == " ":
                if not prev_space:
                    out.append(" ")
                    prev_space = True
            else:
                out.append(out_ch)
                prev_space = False
    cleaned = "".join(out).strip()
    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars].strip()
    return cleaned


def _truncate_bitmap_text(font, text, max_width, tight=True, ellipsis=""):
    """Trim text from the right until it fits within max_width pixels."""
    if not text or max_width <= 0:
        return ""
    w, _ = _measure_ink_bounds(font, text, tight=tight)
    if w <= max_width:
        return text
    if ellipsis:
        trimmed = text[:-1].rstrip(" ._-")
        while trimmed:
            candidate = trimmed + ellipsis
            w, _ = _measure_ink_bounds(font, candidate, tight=tight)
            if w <= max_width:
                return candidate
            trimmed = trimmed[:-1].rstrip(" ._-")
    trimmed = text[:-1].rstrip()
    while trimmed:
        w, _ = _measure_ink_bounds(font, trimmed, tight=tight)
        if w <= max_width:
            return trimmed
        trimmed = trimmed[:-1].rstrip()
    return ""


def _resolve_zap_profile_name(pubkey, profiles, anonymous=False):
    """Choose best ASCII display label for a Nostr pubkey from zap.observer profiles."""
    if anonymous:
        return "ANON"
    profile = profiles.get(pubkey) if isinstance(profiles, dict) else None
    if isinstance(profile, dict):
        for field in ("display_name", "name", "nip05"):
            raw = profile.get(field)
            if not raw:
                continue
            candidate = str(raw).strip()
            if field == "nip05" and "@" in candidate:
                local_part, domain = candidate.split("@", 1)
                candidate = domain if local_part in ("", "_") else local_part
            cleaned = _sanitize_zap_label(candidate, max_chars=20)
            if cleaned and _has_ascii_alnum(cleaned):
                return cleaned
    if isinstance(pubkey, str) and len(pubkey) >= 6:
        return "NPUB.." + _sanitize_zap_label(pubkey[-5:], max_chars=5)
    return "ANON"


def _format_zap_sats(amount):
    """Format sat amounts cleanly for 64x32 labels (exact up to 99999, then K/M)."""
    sats = max(0, int(round(amount)))
    if sats >= 10000000:
        text = "{:.1f}".format(sats / 1000000.0).rstrip("0").rstrip(".")
        return text + "M"
    if sats >= 1000000:
        text = "{:.2f}".format(sats / 1000000.0).rstrip("0").rstrip(".")
        return text + "M"
    if sats >= 100000:
        text = "{:.1f}".format(sats / 1000.0).rstrip("0").rstrip(".")
        return text + "K"
    return str(sats)


def _parse_zap_stats_payload(payload, range_key=None):
    """Parse zap.observer /api/p/{npub} JSON into (sats, count, range_label, handle)."""
    if not isinstance(payload, dict):
        return None
    received = payload.get("received")
    if not isinstance(received, dict):
        return None
    raw_sats = received.get("sats")
    raw_count = received.get("count")
    if raw_sats is None or raw_count is None:
        return None
    if isinstance(raw_sats, bool) or isinstance(raw_count, bool):
        return None
    try:
        sats = max(0, int(round(float(raw_sats))))
        count = max(0, int(round(float(raw_count))))
    except (ValueError, TypeError):
        return None

    owner_handle = ""
    profile = payload.get("profile")
    if isinstance(profile, dict):
        for field in ("display_name", "name", "nip05"):
            raw = profile.get(field)
            if not raw:
                continue
            candidate = str(raw).strip()
            if field == "nip05" and "@" in candidate:
                local_part, domain = candidate.split("@", 1)
                candidate = domain if local_part in ("", "_") else local_part
            cleaned = _sanitize_zap_label(candidate, max_chars=12)
            if cleaned and _has_ascii_alnum(cleaned):
                owner_handle = cleaned
                break

    raw_range = payload.get("range")
    if isinstance(raw_range, str) and raw_range.strip():
        range_label = _sanitize_zap_label(raw_range, max_chars=6)
    else:
        range_label = _sanitize_zap_label(range_key or ZAP_STATS_RANGE, max_chars=6)
    if not range_label:
        range_label = "24H"
    return (sats, count, range_label, owner_handle)


def _parse_zap_feed_payload(payload):
    """Parse zap.observer /api/feed JSON into [(id, amount_sat, sender, comment), ...]."""
    if not isinstance(payload, dict):
        return None
    raw_zaps = payload.get("zaps")
    if not isinstance(raw_zaps, list):
        return None
    profiles = payload.get("profiles")
    if not isinstance(profiles, dict):
        profiles = {}
    parsed = []
    for entry in raw_zaps:
        if not isinstance(entry, dict):
            continue
        zap_id = entry.get("id")
        if not isinstance(zap_id, str) or not zap_id.strip():
            continue
        raw_amount = entry.get("amount_sat")
        if raw_amount is None or isinstance(raw_amount, bool):
            continue
        try:
            amount_sat = int(round(float(raw_amount)))
        except (ValueError, TypeError):
            continue
        if amount_sat <= 0:
            continue
        sender = _resolve_zap_profile_name(
            entry.get("sender", ""),
            profiles,
            anonymous=bool(entry.get("anonymous")),
        )
        comment = _sanitize_zap_label(entry.get("comment", ""), max_chars=36)
        parsed.append((zap_id.strip(), amount_sat, sender, comment))
    return parsed


def _fetch_zap_json(url, label):
    """GET a zap.observer JSON endpoint (non-fatal)."""
    response = None
    try:
        response = matrixportal.network.requests.get(url, timeout=10)
        if response.status_code != 200:
            timed_print(f"Zap ({label}) bad status:", response.status_code)
            return None
        return response.json()
    except (OSError, ValueError, KeyError, TypeError) as e:
        timed_print(f"Zap ({label}) Err:", e)
        return None
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass


def fetch_zap_stats_and_feed(npub, stats_range=None):
    """Fetch profile totals and recent received zaps from zap.observer."""
    if not _is_valid_npub(npub):
        return (None, None)
    clean_npub = npub.strip().lower()
    range_param = (stats_range or ZAP_STATS_RANGE or "24h").strip().lower()
    if range_param not in ZAP_VALID_RANGES:
        range_param = "24h"
    stats_url = ZAP_STATS_API_TEMPLATE.format(npub=clean_npub, range=range_param)
    feed_url = ZAP_FEED_API_TEMPLATE.format(
        npub=clean_npub, range=range_param, limit=max(1, int(ZAP_FEED_LIMIT))
    )
    stats_raw = _fetch_zap_json(stats_url, "stats")
    feed_raw = _fetch_zap_json(feed_url, "feed")
    parsed_stats = (
        _parse_zap_stats_payload(stats_raw, range_key=range_param)
        if stats_raw is not None
        else None
    )
    parsed_feed = (
        _parse_zap_feed_payload(feed_raw) if feed_raw is not None else None
    )
    return (parsed_stats, parsed_feed)


def record_zap_poll_result(parsed_stats, parsed_feed):
    """Update cached zap stats, seed/dedupe seen IDs, and queue fresh zap alerts."""
    global zap_stats_data, zap_last_received, zap_seen_initialized
    global network_stats_render_key

    new_alerts = []
    if parsed_feed is not None:
        if parsed_feed:
            _, latest_amt, latest_sender, latest_comment = parsed_feed[0]
            zap_last_received = (latest_amt, latest_sender, latest_comment)
        else:
            zap_last_received = None

        if not zap_seen_initialized:
            for zap_id, _, _, _ in reversed(parsed_feed):
                if zap_id not in zap_seen_ids:
                    zap_seen_ids.append(zap_id)
            while len(zap_seen_ids) > ZAP_MAX_SEEN_IDS:
                zap_seen_ids.pop(0)
            zap_seen_initialized = True
        else:
            fresh = [
                item for item in parsed_feed if item[0] not in zap_seen_ids
            ]
            for zap_id, amount_sat, sender, comment in reversed(fresh):
                zap_seen_ids.append(zap_id)
                alert = (amount_sat, sender, comment)
                new_alerts.append(alert)
                if ZAP_ALERT_ENABLED:
                    zap_pending_alerts.append(alert)
                    while len(zap_pending_alerts) > ZAP_MAX_PENDING_ALERTS:
                        zap_pending_alerts.pop(0)
                timed_print(
                    "NEW ZAP: +{} sats from {}".format(amount_sat, sender)
                    + (" - " + comment if comment else "")
                )
            while len(zap_seen_ids) > ZAP_MAX_SEEN_IDS:
                zap_seen_ids.pop(0)

    updated_stats = None
    if parsed_stats is not None:
        sats, count, range_label, owner_handle = parsed_stats
        updated_stats = (sats, count, range_label, owner_handle, zap_last_received)
    elif zap_stats_data is not None and parsed_feed is not None:
        sats, count, range_label, owner_handle, _ = zap_stats_data
        updated_stats = (sats, count, range_label, owner_handle, zap_last_received)

    if updated_stats is not None and updated_stats != zap_stats_data:
        zap_stats_data = updated_stats
        timed_print(
            "Zaps ({}): {} sats / {} zaps".format(
                updated_stats[2], updated_stats[0], updated_stats[1]
            )
        )
        if display_mode == "zap stats":
            network_stats_render_key = None
            render_network_stats("zap stats")
    return new_alerts


def update_zap_stats(current_time):
    """Poll zap.observer independently of display rotation (>= 60s cadence)."""
    global last_zap_fetch
    if not ZAP_ENABLED or not zap_owner_npub:
        return
    poll_interval = max(int(ZAP_POLL_INTERVAL), 60)
    if (
        last_zap_fetch is None
        or current_time - last_zap_fetch >= poll_interval
    ):
        parsed_stats, parsed_feed = fetch_zap_stats_and_feed(
            zap_owner_npub, ZAP_STATS_RANGE
        )
        last_zap_fetch = current_time
        if parsed_stats is not None or parsed_feed is not None:
            record_zap_poll_result(parsed_stats, parsed_feed)


def _active_zap_stats():
    """Return zap stats tuple to render on the Zap Counter screen, or None."""
    if not ZAP_ENABLED:
        return None
    if ZAP_PHOTO_MODE:
        return ZAP_PHOTO_SAMPLE
    if zap_owner_npub and zap_stats_data is not None:
        return zap_stats_data
    return None


def _active_zap_alert():
    """Return active/preview (amount_sat, sender, comment) tuple, or None."""
    if not ZAP_ENABLED:
        return None
    if ZAP_PREVIEW_ALERT is not None:
        try:
            amt = max(1, int(round(float(ZAP_PREVIEW_ALERT[0]))))
            sender = _sanitize_zap_label(ZAP_PREVIEW_ALERT[1], max_chars=20) or "ANON"
            comment = (
                _sanitize_zap_label(ZAP_PREVIEW_ALERT[2], max_chars=36)
                if len(ZAP_PREVIEW_ALERT) > 2
                else ""
            )
            return (amt, sender, comment)
        except (ValueError, TypeError, IndexError):
            return None
    if ZAP_ALERT_ENABLED and zap_active_alert is not None:
        return zap_active_alert
    return None


def _measure_ink_bounds(font, text, tight=True):
    """Return (ink_width, min_x) of actually lit pixels for exact centering."""
    min_x = 999
    max_x = -1
    cursor = 0
    for character in text:
        glyph = font.get_glyph(ord(character))
        if glyph is None:
            continue
        x_offset = 0 if tight else glyph.dx
        for row in range(glyph.height):
            for column in range(glyph.width):
                if glyph.bitmap[column, row]:
                    px = cursor + x_offset + column
                    if px < min_x:
                        min_x = px
                    if px > max_x:
                        max_x = px
        if tight:
            cursor += 2 if character == " " else glyph.width + 1
        else:
            cursor += max(glyph.shift_x, glyph.dx + glyph.width + 1)
    if max_x < min_x:
        return 0, 0
    return max_x - min_x + 1, min_x


def _draw_zap_icon(bitmap, rows, origin_x, origin_y):
    """Draw a compact pixel-art sprite using BTC_HISTORY_ICON_COLORS."""
    for row_idx, row_pixels in enumerate(rows):
        py = origin_y + row_idx
        if not (0 <= py < 32):
            continue
        for col_idx, pixel_ch in enumerate(row_pixels):
            color_idx = BTC_HISTORY_ICON_COLORS.get(pixel_ch, 0)
            if color_idx:
                px = origin_x + col_idx
                if 0 <= px < 64:
                    bitmap[px, py] = color_idx


def render_zap_stats_screen(stats_data):
    """Render Nostr Zap Counter: totals, zap count, and latest zap."""
    if network_stats_bitmap is None or stats_data is None:
        return
    network_stats_bitmap.fill(0)
    sats, count, range_label, _owner_handle, last_zap = stats_data

    # Top bar (y=1..5): ZAPS (purple) on left, range badge (amber) on right
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, "ZAPS", 2, 1, STATS_PURPLE, tight=True
    )
    rng_text = _sanitize_zap_label(range_label or "24H", max_chars=5) or "24H"
    rng_w, _ = _measure_ink_bounds(chart_loading_font, rng_text, tight=True)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        rng_text,
        62 - rng_w,
        1,
        STATS_AMBER,
        tight=True,
    )

    # Middle block (y=9..22): bolt + stacked sats/count, centered horizontally as a unit
    sats_text = _format_zap_sats(sats)
    sats_w, _ = _measure_ink_bounds(chart_header_font, sats_text, tight=True)
    count_int = max(0, int(count))
    if count_int == 1:
        count_text = "1 ZAP"
    else:
        count_text = "{} ZAPS".format(_format_compact_count(count_int))
    count_text = _truncate_bitmap_text(chart_loading_font, count_text, 44, tight=True)
    count_w, _ = _measure_ink_bounds(chart_loading_font, count_text, tight=True)

    bolt_ink_w = 10  # "bolt" sprite ink spans columns 2..11 inside its 14px frame
    mid_gap = 4
    text_block_w = max(sats_w, count_w)
    mid_total_w = bolt_ink_w + mid_gap + text_block_w
    block_x = max(2, (64 - mid_total_w) // 2)
    _draw_pixel_icon(network_stats_bitmap, "bolt", block_x - 2, 9)

    text_x = block_x + bolt_ink_w + mid_gap
    _draw_bitmap_text(
        network_stats_bitmap, chart_header_font, sats_text, text_x, 10, STATS_WHITE, tight=True
    )
    _draw_bitmap_text(
        network_stats_bitmap, chart_loading_font, count_text, text_x, 18, STATS_CYAN, tight=True
    )

    # Bottom row (y=26..30): centered latest zap (amount + sender) or zap.observer attribution
    if last_zap is not None:
        last_amt, last_sender, _ = last_zap
        amt_text = _format_zap_sats(last_amt)
        amt_w, _ = _measure_ink_bounds(chart_loading_font, amt_text, tight=True)
        sender_gap = 3
        sender_text = ""
        sender_w = 0
        sender_avail = 60 - amt_w - sender_gap
        if sender_avail >= 4 and last_sender:
            sender_text = _truncate_bitmap_text(
                chart_loading_font, last_sender, sender_avail, tight=True, ellipsis="..."
            )
            if sender_text:
                sender_w, _ = _measure_ink_bounds(chart_loading_font, sender_text, tight=True)
        row_w = amt_w + (sender_gap + sender_w if sender_text else 0)
        row_x = max(2, (64 - row_w) // 2)
        _draw_bitmap_text(
            network_stats_bitmap, chart_loading_font, amt_text, row_x, 26, STATS_GREEN, tight=True
        )
        if sender_text:
            _draw_bitmap_text(
                network_stats_bitmap,
                chart_loading_font,
                sender_text,
                row_x + amt_w + sender_gap,
                26,
                STATS_WHITE,
                tight=True,
            )
    else:
        attr = "ZAP.OBSERVER"
        attr_w, attr_min = _measure_ink_bounds(chart_loading_font, attr, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            attr,
            max(2, (64 - attr_w) // 2 - attr_min),
            26,
            STATS_DIM,
            tight=True,
        )


def render_zap_alert_screen(alert_data):
    """Render celebratory live NEW ZAP! interrupt card with bolt, amount, and sender."""
    if network_stats_bitmap is None or alert_data is None:
        return
    network_stats_bitmap.fill(0)
    amount_sat, sender, _ = alert_data

    # Top (y=0) and bottom (y=31) Nostr purple borders with amber corner accents
    for col in range(2, 62):
        border_color = STATS_AMBER if (col < 5 or col > 58) else STATS_PURPLE
        network_stats_bitmap[col, 0] = border_color
        network_stats_bitmap[col, 31] = border_color

    # Title (y=2..6), centered on exact drawn ink
    title = "NEW ZAP!"
    title_w, title_min = _measure_ink_bounds(chart_loading_font, title, tight=False)
    _draw_bitmap_text(
        network_stats_bitmap,
        chart_loading_font,
        title,
        max(1, (64 - title_w) // 2 - title_min),
        2,
        STATS_AMBER,
        tight=False,
    )

    # Hero row (y=10..21): sharp lightning bolt + bold amount, centered on exact ink
    amt_str = _format_zap_sats(amount_sat)
    hero_font = big_number_font if big_number_font is not None else chart_header_font
    amt_w, amt_min = _measure_ink_bounds(hero_font, amt_str, tight=True)
    bolt_w = len(ZAP_MINI_BOLT_ICON[0])
    bolt_gap = 3 if (bolt_w + 3 + amt_w <= 60) else 2
    use_big_bolt = (hero_font is big_number_font) and (bolt_w + bolt_gap + amt_w <= 60)
    if not use_big_bolt:
        hero_font = chart_header_font
        amt_w, amt_min = _measure_ink_bounds(hero_font, amt_str, tight=True)
        bolt_gap = 2
        total_w = amt_w
        hero_x = max(2, (64 - total_w) // 2 - amt_min)
        _draw_bitmap_text(
            network_stats_bitmap, hero_font, amt_str, hero_x, 13, STATS_WHITE, tight=True
        )
    else:
        total_w = bolt_w + bolt_gap + amt_w
        hero_x = max(2, (64 - total_w) // 2)
        _draw_zap_icon(network_stats_bitmap, ZAP_MINI_BOLT_ICON, hero_x, 10)
        _draw_bitmap_text(
            network_stats_bitmap,
            hero_font,
            amt_str,
            hero_x + bolt_w + bolt_gap - amt_min,
            10,
            STATS_WHITE,
            tight=True,
        )

    # Bottom sender line (y=25..29, symmetric 1px above bottom border & 3px below hero)
    clean_sender = _sanitize_zap_label(sender or "ANON", max_chars=24) or "ANON"
    sender_line = _truncate_bitmap_text(
        chart_loading_font, clean_sender, 60, tight=True, ellipsis="..."
    )
    if sender_line:
        sender_w, sender_min = _measure_ink_bounds(chart_loading_font, sender_line, tight=True)
        _draw_bitmap_text(
            network_stats_bitmap,
            chart_loading_font,
            sender_line,
            max(2, (64 - sender_w) // 2 - sender_min),
            25,
            STATS_CYAN,
            tight=True,
        )


def _xmas_day_of_year(month, day):
    """Day of year for a (month, day) in a non-leap year (exact enough for Nov/Dec)."""
    starts = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)
    return starts[month - 1] + day


def _xmas_today():
    """Return (month, day) for the theme, or None while the clock is unsynced."""
    if XMAS_PREVIEW_DATE is not None:
        return (int(XMAS_PREVIEW_DATE[0]), int(XMAS_PREVIEW_DATE[1]))
    try:
        local_time = get_local_time_struct()
    except Exception:
        return None
    if local_time is None:
        return None
    year = getattr(local_time, "tm_year", None)
    if year is not None and year < 2020:
        return None
    return (local_time.tm_mon, local_time.tm_mday)


def _xmas_date_in_season(today):
    if today is None:
        return False
    start = tuple(XMAS_SEASON_START)
    end = tuple(XMAS_SEASON_END)
    if start <= end:
        return start <= today <= end
    return today >= start or today <= end


def update_xmas_season(current_time, force=False):
    """Refresh xmas_in_season about once a minute; return the cached result."""
    global xmas_in_season, xmas_last_season_check
    if not XMAS_ENABLED:
        xmas_in_season = False
        return False
    if (
        not force
        and xmas_last_season_check is not None
        and current_time - xmas_last_season_check < XMAS_SEASON_CHECK_INTERVAL
    ):
        return xmas_in_season
    xmas_last_season_check = current_time
    xmas_in_season = _xmas_date_in_season(_xmas_today())
    return xmas_in_season


def _xmas_days_left(today):
    """Days until Dec 25, or 0 on/after Christmas (Jan/Feb count as after)."""
    if today is None or today[0] < 3:
        return 0
    return max(_xmas_day_of_year(12, 25) - _xmas_day_of_year(today[0], today[1]), 0)


def _draw_xmas_art(bitmap, rows, origin_x, origin_y, record=None, flip=False):
    for row_idx, row_pixels in enumerate(rows):
        py = origin_y + row_idx
        if py < 0 or py >= 32:
            continue
        last_col = len(row_pixels) - 1
        for col_idx, pixel_ch in enumerate(row_pixels):
            color_idx = XMAS_ART_COLORS.get(pixel_ch, 0)
            if color_idx:
                px = origin_x + (last_col - col_idx if flip else col_idx)
                if 0 <= px < 64:
                    bitmap[px, py] = color_idx
                    if record is not None:
                        record.append((px, py))


def _draw_xmas_centered(bitmap, font, text, center_x, top, color_index, tight=True):
    tools = _xmas_tools()
    if tools is not None:
        sprite, text_w, height = _xmas_text_sprite(font, text, color_index, tight)
        _xmas_blit(tools, bitmap, sprite, center_x - text_w // 2, top, text_w, height)
        return
    text_w, _ = _measure_bitmap_text(font, text, tight=tight)
    _draw_bitmap_text(bitmap, font, text, center_x - text_w // 2, top, color_index, tight=tight)


def _xmas_reset_flake(flake, anywhere):
    flake[0] = random.randint(0, 63)
    flake[1] = random.randint(0, 27) if anywhere else -random.randint(1, 6)
    flake[2] = random.randint(30, 75) / 10.0
    flake[3] = random.randint(0, 7)
    flake[4] = STATS_WHITE if flake[2] >= 5.0 else STATS_DIM


def render_xmas_screen(today):
    """Draw the static Christmas scene and reset the snow/sleigh animation state."""
    global xmas_scene, xmas_pile, xmas_flakes, xmas_dynamic_pixels, xmas_last_frame
    global xmas_screen_started_ns
    if network_stats_bitmap is None or today is None:
        return
    bitmap = network_stats_bitmap
    bitmap.fill(0)
    _draw_xmas_art(bitmap, XMAS_TREE_ART, XMAS_TREE_X, XMAS_TREE_Y)
    _draw_xmas_art(
        bitmap,
        XMAS_STAR_ART,
        XMAS_TREE_X + XMAS_STAR_CENTER[0] - 2,
        XMAS_TREE_Y + XMAS_STAR_CENTER[1] - 1,
    )
    for present_art, present_x, present_y in XMAS_PRESENTS:
        _draw_xmas_art(bitmap, present_art, present_x, present_y)

    center_x = 41
    days_left = _xmas_days_left(today)
    if days_left >= 2:
        _draw_xmas_centered(bitmap, chart_loading_font, "CHRISTMAS", center_x, 8, STATS_RED)
        number = str(days_left)
        number_w, _ = _measure_bitmap_text(chart_header_font, number, tight=True)
        label_w, _ = _measure_bitmap_text(chart_loading_font, "DAYS", tight=True)
        start_x = center_x - (number_w + 3 + label_w) // 2
        _draw_bitmap_text(bitmap, chart_header_font, number, start_x, 15, STATS_WHITE, tight=True)
        _draw_bitmap_text(
            bitmap, chart_loading_font, "DAYS", start_x + number_w + 3, 16, STATS_GREEN, tight=True
        )
        _draw_xmas_centered(
            bitmap, chart_loading_font, "{} BLOCKS".format(days_left * 144), center_x, 23, STATS_ORANGE
        )
    elif days_left == 1:
        _draw_xmas_centered(bitmap, chart_loading_font, "CHRISTMAS", center_x, 8, STATS_RED)
        _draw_xmas_centered(bitmap, chart_loading_font, "EVE", center_x, 15, STATS_AMBER)
        _draw_xmas_centered(bitmap, chart_loading_font, "144 BLOCKS", center_x, 23, STATS_ORANGE)
    else:
        _draw_xmas_centered(bitmap, chart_loading_font, "MERRY", center_x, 8, STATS_RED)
        _draw_xmas_centered(bitmap, chart_loading_font, "CHRISTMAS", center_x, 15, STATS_GREEN)
        footer = str(XMAS_GREETING_FOOTER or "").upper()
        if footer:
            _draw_xmas_centered(bitmap, chart_loading_font, footer, center_x, 23, STATS_AMBER)

    # Settled snow along the bottom: 1-2 rows with a few drifts
    xmas_pile = bytearray(64)
    for column in range(64):
        height = 2 if (column * 7) % 11 < 4 else 1
        for row in range(32 - height, 32):
            bitmap[column, row] = STATS_WHITE
        xmas_pile[column] = height

    scene = bytearray(64 * 32)
    for row in range(32):
        base = row * 64
        for column in range(64):
            scene[base + column] = bitmap[column, row]
    xmas_scene = scene

    count = max(int(XMAS_SNOWFLAKES), 0)
    xmas_flakes = []
    for _ in range(count):
        flake = [0, 0.0, 0.0, 0, STATS_WHITE]
        _xmas_reset_flake(flake, True)
        xmas_flakes.append(flake)
    xmas_dynamic_pixels = []
    xmas_last_frame = None
    xmas_screen_started_ns = None


def _xmas_settle(column):
    """Grow the snow pile under a landed flake unless it would cover the scene."""
    height = xmas_pile[column]
    if height >= XMAS_SNOW_PILE_MAX or random.randint(0, 99) >= 30:
        return
    row = 31 - height
    if xmas_scene[row * 64 + column] != 0:
        return
    xmas_pile[column] = height + 1
    xmas_scene[row * 64 + column] = STATS_WHITE
    network_stats_bitmap[column, row] = STATS_WHITE


def _xmas_now_ns(current_time):
    """Animation clock in integer nanoseconds.

    CircuitPython floats keep only about 22 bits, so time.monotonic() gets coarse as
    uptime grows (about 20 ms after a day, 150 ms after a week) and animation would
    stutter. Use monotonic_ns() where the firmware has it.
    """
    clock_ns = getattr(time, "monotonic_ns", None)
    if clock_ns is not None:
        return clock_ns()
    return int(current_time * 1000000000)


def _xmas_anchor_ns(now_ns, current_time):
    """Start of the current display mode on the nanosecond clock."""
    return now_ns - int(max(current_time - display_mode_started, 0.0) * 1000000000)


def _xmas_frame_due(last_ns, now_ns, interval):
    return last_ns is None or now_ns - last_ns >= int(interval * 750000000)


def _xmas_set_refresh_hold(hold):
    """Turn display auto-refresh off (hold=True) or back on.

    With auto-refresh on, displayio can push a frame to the panel while it is only half
    drawn, which shows as flicker. While held, each finished frame is pushed once.
    """
    global xmas_refresh_held
    if hold == xmas_refresh_held:
        return
    display = getattr(matrixportal, "display", None)
    if display is None:
        return
    try:
        display.auto_refresh = not hold
    except Exception as e:
        timed_print("Christmas refresh hold failed:", e)
        return
    xmas_refresh_held = hold


def _xmas_push_frame():
    """Send a finished frame to the panel while auto-refresh is held."""
    if not xmas_refresh_held:
        return
    refresh = getattr(getattr(matrixportal, "display", None), "refresh", None)
    if refresh is not None:
        try:
            refresh()
        except Exception:
            pass


def xmas_hold_fetches():
    """True while a cut scene plays, so slow network fetches wait until it ends."""
    return XMAS_ENABLED and XMAS_HOLD_FETCHES_IN_CUTSCENE and display_mode == XMAS_CUTSCENE_MODE


def xmas_next_frame_delay(current_time):
    """Seconds until the running Christmas animation wants its next frame."""
    if display_mode == XMAS_CUTSCENE_MODE:
        last_ns, interval = xmas_cutscene_last_frame, XMAS_CUTSCENE_FRAME_INTERVAL
    elif display_mode == "christmas":
        last_ns, interval = xmas_last_frame, XMAS_FRAME_INTERVAL
    else:
        last_ns, interval = xmas_dash_last_frame, XMAS_FRAME_INTERVAL
    if last_ns is None:
        return 0.0
    wait = interval - (_xmas_now_ns(current_time) - last_ns) / 1000000000
    return min(max(wait, 0.0), interval)


def xmas_prof_mark(slot):
    """Add the time since the previous mark to a main-loop section (cut scenes only)."""
    global xmas_prof_last_ns
    prof = xmas_loop_prof
    if prof is None or display_mode != XMAS_CUTSCENE_MODE:
        xmas_prof_last_ns = None
        return
    now_ns = _xmas_now_ns(0.0)
    if xmas_prof_last_ns is not None:
        prof[slot] += now_ns - xmas_prof_last_ns
        if slot == 0:
            prof[5] += 1
    xmas_prof_last_ns = now_ns


def _xmas_log_cutscene_stats(current_time):
    stats = xmas_cutscene_stats
    if not XMAS_LOG_FPS or stats is None or stats[0] == 0 or xmas_cutscene_started_ns is None:
        return
    frames = stats[0]
    shown_for = (_xmas_now_ns(current_time) - xmas_cutscene_started_ns) / 1000000000
    fps = frames / shown_for if shown_for > 0 else 0.0
    # One %-format string: CircuitPython cannot join adjacent f-strings that hold {fields}
    timed_print(
        "Cut scene %s: %d frames in %.1fs (%.1f fps), draw avg %d ms max %d ms, longest gap %d ms"
        % (
            xmas_cutscene_kind,
            frames,
            shown_for,
            fps,
            stats[1] // frames // 1000000,
            stats[2] // 1000000,
            stats[3] // 1000000,
        )
    )
    timed_print(
        "  push avg %d ms max %d ms, gc before %d ms"
        % (stats[4] // frames // 1000000, stats[5] // 1000000, stats[6] // 1000000)
    )
    prof = xmas_loop_prof
    if prof is not None and prof[5] > 0:
        loops = prof[5]
        timed_print(
            "  loop avg (ms): sleep %.1f, fetch %.1f, mode %.1f, frame %.1f, rest %.1f over %d loops"
            % (
                prof[0] / loops / 1000000,
                prof[1] / loops / 1000000,
                prof[2] / loops / 1000000,
                prof[3] / loops / 1000000,
                prof[4] / loops / 1000000,
                loops,
            )
        )


def _step_xmas_screen(current_time):
    global xmas_last_frame, xmas_dynamic_pixels, xmas_screen_started_ns
    if network_stats_bitmap is None or xmas_scene is None or xmas_flakes is None:
        return False
    now_ns = _xmas_now_ns(current_time)
    if not _xmas_frame_due(xmas_last_frame, now_ns, XMAS_FRAME_INTERVAL):
        return False
    dt = 0.0 if xmas_last_frame is None else min((now_ns - xmas_last_frame) / 1000000000, 0.25)
    xmas_last_frame = now_ns
    if xmas_screen_started_ns is None:
        xmas_screen_started_ns = _xmas_anchor_ns(now_ns, current_time)
    _xmas_set_refresh_hold(True)
    bitmap = network_stats_bitmap
    scene = xmas_scene
    for px, py in xmas_dynamic_pixels:
        bitmap[px, py] = scene[py * 64 + px]
    drawn = []
    elapsed = (now_ns - xmas_screen_started_ns) / 1000000000
    sway_tick = int(elapsed * 4)

    for flake in xmas_flakes:
        flake[1] += flake[2] * dt
        column = (flake[0] + XMAS_WOBBLE[(sway_tick + flake[3]) % 8]) % 64
        row = int(flake[1])
        if row >= 32 - xmas_pile[column]:
            _xmas_settle(column)
            _xmas_reset_flake(flake, False)
            continue
        if row >= 0 and scene[row * 64 + column] == 0:
            bitmap[column, row] = flake[4]
            drawn.append((column, row))

    light_tick = int(elapsed / 0.45)
    light_count = len(XMAS_LIGHT_COLORS)
    for idx, (lx, ly) in enumerate(XMAS_LIGHTS):
        bitmap[XMAS_TREE_X + lx, XMAS_TREE_Y + ly] = XMAS_LIGHT_COLORS[(light_tick + idx * 2) % light_count]
    star_x = XMAS_TREE_X + XMAS_STAR_CENTER[0]
    star_y = XMAS_TREE_Y + XMAS_STAR_CENTER[1]
    star_color = STATS_WHITE if int(elapsed / 0.3) % 3 == 0 else STATS_AMBER
    bitmap[star_x, star_y] = star_color

    if XMAS_SLEIGH_ENABLED and elapsed >= XMAS_SLEIGH_DELAY:
        sleigh_x = -XMAS_SLEIGH_WIDTH + int((elapsed - XMAS_SLEIGH_DELAY) * XMAS_SLEIGH_SPEED)
        if sleigh_x < 64:
            sleigh_y = XMAS_SLEIGH_Y + (1 if int(elapsed * 3) % 4 >= 2 else 0)
            frame = XMAS_SLEIGH_FRAMES[int(elapsed * 6) % len(XMAS_SLEIGH_FRAMES)]
            _draw_xmas_art(bitmap, frame, sleigh_x, sleigh_y, drawn)
    xmas_dynamic_pixels = drawn
    _xmas_push_frame()
    return True


def _step_xmas_dashboard_snow(current_time):
    global xmas_dash_flakes, xmas_dash_last_frame
    if xmas_snow_bitmap is None or not xmas_in_season or not XMAS_DASHBOARD_SNOW:
        return False
    now_ns = _xmas_now_ns(current_time)
    if not _xmas_frame_due(xmas_dash_last_frame, now_ns, XMAS_FRAME_INTERVAL):
        return False
    dt = 0.0 if xmas_dash_last_frame is None else min((now_ns - xmas_dash_last_frame) / 1000000000, 0.25)
    xmas_dash_last_frame = now_ns
    if xmas_dash_flakes is None:
        xmas_dash_flakes = []
        for _ in range(max(int(XMAS_DASHBOARD_SNOWFLAKES), 0)):
            flake = [0, 0.0, 0.0, 0, STATS_WHITE, -1, -1]
            _xmas_reset_flake(flake, True)
            xmas_dash_flakes.append(flake)
    sway_tick = now_ns // 250000000
    for flake in xmas_dash_flakes:
        if flake[5] >= 0:
            xmas_snow_bitmap[flake[5], flake[6]] = 0
            flake[5] = -1
        flake[1] += flake[2] * dt
        row = int(flake[1])
        if row >= 32:
            _xmas_reset_flake(flake, False)
            continue
        if row >= 0:
            column = (flake[0] + XMAS_WOBBLE[(sway_tick + flake[3]) % 8]) % 64
            xmas_snow_bitmap[column, row] = 1
            flake[5] = column
            flake[6] = row
    return True


def _draw_xmas_art_scaled(bitmap, rows, origin_x, origin_y, scale):
    """Draw pixel art with each art pixel as a scale x scale block, clipped to 64x32."""
    if scale <= 1:
        _draw_xmas_art(bitmap, rows, origin_x, origin_y)
        return
    for row_idx, row_pixels in enumerate(rows):
        base_y = origin_y + row_idx * scale
        if base_y >= 32 or base_y + scale <= 0:
            continue
        for col_idx, pixel_ch in enumerate(row_pixels):
            color_idx = XMAS_ART_COLORS.get(pixel_ch, 0)
            if not color_idx:
                continue
            base_x = origin_x + col_idx * scale
            for dy in range(scale):
                py = base_y + dy
                if py < 0 or py >= 32:
                    continue
                for dx in range(scale):
                    px = base_x + dx
                    if 0 <= px < 64:
                        bitmap[px, py] = color_idx


def _xmas_cutscene_wanted(from_mode, to_mode):
    """Play a cut scene only between the dashboard and the feature rotation."""
    if not (XMAS_ENABLED and XMAS_CUTSCENES_ENABLED and xmas_in_season and XMAS_CUTSCENES):
        return False
    if network_stats_bitmap is None:
        return False
    interrupts = ("zap alert", "all time high", XMAS_CUTSCENE_MODE)
    if from_mode in interrupts or to_mode in interrupts:
        return False
    if XMAS_CUTSCENE_EVERY_SCREEN:
        return True
    return (from_mode == "dashboard") != (to_mode == "dashboard")


def start_xmas_cutscene():
    """Pick the next cut scene in turn and reset its snow."""
    global xmas_cutscene_kind, xmas_cutscene_index, xmas_cutscene_seeds, xmas_cutscene_last_frame
    global xmas_cutscene_started_ns, xmas_cutscene_stats, xmas_loop_prof, xmas_prof_last_ns
    xmas_cutscene_kind = XMAS_CUTSCENES[xmas_cutscene_index % len(XMAS_CUTSCENES)]
    xmas_cutscene_index += 1
    seeds = []
    for _ in range(14):
        seeds.append(
            [random.randint(0, 63), random.randint(0, 35), random.randint(30, 80) / 10.0, random.randint(0, 7)]
        )
    xmas_cutscene_seeds = seeds
    xmas_cutscene_last_frame = None
    xmas_cutscene_started_ns = None
    xmas_cutscene_stats = [0, 0, 0, 0, 0, 0, 0] if XMAS_LOG_FPS else None
    xmas_loop_prof = [0, 0, 0, 0, 0, 0] if XMAS_LOG_FPS else None
    xmas_prof_last_ns = None
    if XMAS_GC_BEFORE_CUTSCENE:
        gc_started = _xmas_now_ns(0.0)
        gc.collect()
        if xmas_cutscene_stats is not None:
            xmas_cutscene_stats[6] = _xmas_now_ns(0.0) - gc_started
    if network_stats_bitmap is not None:
        network_stats_bitmap.fill(0)


def _draw_xmas_cutscene_snow(bitmap, elapsed):
    sway_tick = int(elapsed * 4)
    for x0, y0, speed, phase in xmas_cutscene_seeds:
        row = int(y0 + speed * elapsed) % 36 - 2
        if 0 <= row < 32:
            column = (x0 + XMAS_WOBBLE[(sway_tick + phase) % 8]) % 64
            bitmap[column, row] = STATS_WHITE if speed >= 5.5 else STATS_DIM


def _draw_xmas_cutscene_sleigh(bitmap, elapsed):
    """Night sky, moon and a double-size sleigh galloping across the panel."""
    _xmas_sky(bitmap, elapsed, moon=False, only_empty=True)
    _draw_xmas_cutscene_snow(bitmap, elapsed)
    width = XMAS_SLEIGH_WIDTH * 2
    sleigh_x = -width + int(elapsed / XMAS_CUTSCENE_DURATION * (64 + width + 12))
    sleigh_y = 12 + (1 if int(elapsed * 4) % 2 else 0)
    sparkle = int(elapsed * 10)
    for idx in range(7):
        trail_x = sleigh_x - 2 - idx * 4
        trail_y = sleigh_y + 10 + (idx * 3 + sparkle) % 3 - 1
        if 0 <= trail_x < 64 and 0 <= trail_y < 32:
            bitmap[trail_x, trail_y] = STATS_AMBER if (idx + sparkle) % 2 else STATS_WHITE
    frame = XMAS_SLEIGH_FRAMES[int(elapsed * 8) % len(XMAS_SLEIGH_FRAMES)]
    _xmas_blit_art(bitmap, frame, sleigh_x, sleigh_y, 2)


def _draw_xmas_cutscene_presents(bitmap, elapsed):
    """Presents drop from the sky and stack up, then a greeting blinks."""
    _draw_xmas_cutscene_snow(bitmap, elapsed)
    gravity = 45.0  # pixels per second squared, halved (y = gravity * t * t)
    for art, scale, left_x, bottom_y, start in XMAS_PRESENT_DROPS:
        t = elapsed - start
        if t < 0:
            continue
        height = len(art) * scale
        land_top = bottom_y - height + 1
        top = -height + int(gravity * t * t)
        if top >= land_top:
            land_time = ((land_top + height) / gravity) ** 0.5
            top = land_top - (1 if 0.0 < t - land_time < 0.12 else 0)
        _xmas_blit_art(bitmap, art, left_x, top, scale)
    if elapsed >= 2.7 and XMAS_PRESENTS_TEXT:
        color = STATS_RED if int(elapsed * 4) % 2 else STATS_AMBER
        _draw_xmas_centered(bitmap, chart_loading_font, XMAS_PRESENTS_TEXT, 32, 1, color)


def _draw_xmas_cutscene_santa(bitmap, elapsed):
    """Santa rises into view, laughs HO HO HO and winks."""
    _draw_xmas_cutscene_snow(bitmap, elapsed)
    santa_x = 2
    rise = min(elapsed / 0.6, 1.0)
    santa_y = 32 - int(rise * 25)
    _xmas_blit_art(bitmap, XMAS_SANTA_ART, santa_x, santa_y)
    beat = elapsed % 3.0  # Laugh and wink again every 3 s
    laughs = 0
    for idx in range(3):
        if beat >= 0.8 + idx * 0.6:
            laughs = idx + 1
    mouth_open = laughs > 0 and beat - (0.8 + (laughs - 1) * 0.6) < 0.35
    if mouth_open:
        for mouth_x, mouth_y in XMAS_SANTA_MOUTH:
            py = santa_y + mouth_y
            if 0 <= py < 32:
                bitmap[santa_x + mouth_x, py] = 0
    if 2.5 <= beat < 2.9:
        wink_x, wink_y = XMAS_SANTA_EYES[1]
        if 0 <= santa_y + wink_y < 32:
            bitmap[santa_x + wink_x, santa_y + wink_y] = STATS_SKIN
    colors = (STATS_RED, STATS_WHITE, STATS_GREEN)
    for idx in range(laughs):
        _draw_xmas_centered(bitmap, chart_header_font, "HO", 44, 6 + idx * 8, colors[idx])


def _xmas_noise(column, row, frame_no):
    """Cheap deterministic 0..255 noise that stays within small-int range."""
    h = column * 1103 + row * 2903 + frame_no * 4513 + column * row * 197
    h = ((h ^ (h >> 5)) & 0xFFFF) * 1021
    return (h >> 7) & 255


def _draw_xmas_cutscene_blizzard(bitmap, elapsed):
    """A wall of snow sweeps across the panel and clears to the next screen."""
    band = 22
    progress = elapsed / XMAS_CUTSCENE_DURATION
    edge = -4 + int(progress * (64 + band + 8))
    frame_no = int(elapsed * 12)
    for column in range(max(edge - band, 0), min(edge + 1, 64)):
        depth = edge - column
        if depth < 4:
            threshold = 110
        elif depth < band - 6:
            threshold = 210
        else:
            threshold = 60
        for row in range(32):
            noise = _xmas_noise(column, row, frame_no)
            if noise < threshold:
                bitmap[column, row] = STATS_WHITE if noise < (threshold * 2) // 3 else STATS_DIM
    for x0, y0, speed, phase in xmas_cutscene_seeds:
        column = int(x0 + elapsed * (30 + speed * 6)) % 80
        row = (y0 + phase) % 32
        if edge < column < 64:
            bitmap[column, row] = STATS_WHITE


def xmas_skip_mode_check(current_time):
    """True to skip the screen-schedule check while a Christmas animation runs.

    The check costs about 30 ms on the board. A cut scene skips it until its time is up;
    the Christmas screen runs it every XMAS_MODE_CHECK_INTERVAL seconds, so interrupts
    (zap alerts, all-time highs) still arrive within that time.
    """
    global xmas_mode_checked_at
    # A waiting zap alert or all-time high is cheap to see and interrupts at once
    if XMAS_ENABLED and not zap_pending_alerts and not ath_pending_interrupt:
        if display_mode == XMAS_CUTSCENE_MODE and xmas_cutscene_kind is not None:
            if 0 <= current_time - display_mode_started < XMAS_CUTSCENE_DURATION:
                return True
        elif display_mode == "christmas":
            checked = xmas_mode_checked_at
            if checked is not None and 0 <= current_time - checked < XMAS_MODE_CHECK_INTERVAL:
                return True
    xmas_mode_checked_at = current_time
    return False


def _xmas_tools():
    """bitmaptools when sprites are on and the firmware has it, else None."""
    if not XMAS_USE_SPRITES:
        return None
    return globals().get("bitmaptools")


def _xmas_new_bitmap(width, height):
    return displayio.Bitmap(width, height, len(STATS_COLORS) + 1)


def _xmas_blit(tools, bitmap, source, x, y, width, height):
    """Blit source[0:width, 0:height] to (x, y), clipped to the panel.

    bitmaptools.blit refuses a negative x or y, so the source window is clipped instead.
    Index 0 in the source is transparent.
    """
    x1 = -x if x < 0 else 0
    y1 = -y if y < 0 else 0
    x2 = min(width, 64 - x)
    y2 = min(height, 32 - y)
    if x1 >= x2 or y1 >= y2:
        return
    tools.blit(bitmap, source, x + x1, y + y1, x1=x1, y1=y1, x2=x2, y2=y2, skip_source_index=0)


def _xmas_art_sprite(rows, scale, flip):
    key = (id(rows), scale, flip)
    sprite = xmas_sprite_cache.get(key)
    if sprite is None:
        width = 0
        for row_pixels in rows:
            width = max(width, len(row_pixels))
        sprite = _xmas_new_bitmap(width * scale, len(rows) * scale)
        for row_idx, row_pixels in enumerate(rows):
            last_col = len(row_pixels) - 1
            for col_idx, pixel_ch in enumerate(row_pixels):
                color_idx = XMAS_ART_COLORS.get(pixel_ch, 0)
                if color_idx:
                    base_x = (last_col - col_idx if flip else col_idx) * scale
                    for dy in range(scale):
                        for dx in range(scale):
                            sprite[base_x + dx, row_idx * scale + dy] = color_idx
        xmas_sprite_cache[key] = sprite
    return sprite


def _xmas_blit_art(bitmap, rows, x, y, scale=1, flip=False):
    """Draw pixel art from a cached bitmap in one blit; pixel by pixel without bitmaptools."""
    tools = _xmas_tools()
    if tools is None:
        if scale > 1:
            _draw_xmas_art_scaled(bitmap, rows, x, y, scale)
        else:
            _draw_xmas_art(bitmap, rows, x, y, flip=flip)
        return
    sprite = _xmas_art_sprite(rows, scale, flip)
    _xmas_blit(tools, bitmap, sprite, x, y, sprite.width, sprite.height)


def _xmas_text_sprite(font, text, color_index, tight):
    key = (id(font), text, color_index, tight)
    entry = xmas_sprite_cache.get(key)
    if entry is None:
        text_w, text_top = _measure_bitmap_text(font, text, tight=tight)
        height = 0
        for character in text:
            glyph = font.get_glyph(ord(character))
            if glyph is not None:
                height = max(height, -glyph.dy - text_top)
        sprite = _xmas_new_bitmap(64, 32)
        _draw_bitmap_text(sprite, font, text, 0, 0, color_index, tight=tight)
        entry = (sprite, min(text_w, 64), min(height, 32))
        xmas_sprite_cache[key] = entry
    return entry


def _xmas_rect(bitmap, x, y, width, height, color):
    """Fill a rectangle clipped to the 64x32 panel."""
    x0 = max(x, 0)
    x1 = min(x + width, 64)
    y0 = max(y, 0)
    y1 = min(y + height, 32)
    if x0 >= x1 or y0 >= y1:
        return
    tools = globals().get("bitmaptools")
    if tools is not None:
        tools.fill_region(bitmap, x0, y0, x1, y1, color)
        return
    for py in range(y0, y1):
        for px in range(x0, x1):
            bitmap[px, py] = color


def _xmas_circle(bitmap, cx, cy, radius, color):
    """Fill a circle clipped to the 64x32 panel."""
    tools = _xmas_tools() if color else None
    if tools is not None:
        key = ("circle", radius, color)
        sprite = xmas_sprite_cache.get(key)
        if sprite is None:
            size = radius * 2 + 1
            sprite = _xmas_new_bitmap(size, size)
            _xmas_circle_pixels(sprite, radius, radius, radius, color, size, size)
            xmas_sprite_cache[key] = sprite
        _xmas_blit(tools, bitmap, sprite, cx - radius, cy - radius, sprite.width, sprite.height)
        return
    _xmas_circle_pixels(bitmap, cx, cy, radius, color, 64, 32)


def _xmas_circle_pixels(bitmap, cx, cy, radius, color, max_x, max_y):
    limit = radius * radius + radius
    for dy in range(-radius, radius + 1):
        py = cy + dy
        if py < 0 or py >= max_y:
            continue
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy <= limit:
                px = cx + dx
                if 0 <= px < max_x:
                    bitmap[px, py] = color


def _xmas_set(bitmap, x, y, color):
    if 0 <= x < 64 and 0 <= y < 32:
        bitmap[x, y] = color


def _xmas_sky(bitmap, elapsed, moon=True, only_empty=False):
    twinkle = int(elapsed * 3)
    for star_x, star_y in XMAS_SKY_STARS:
        if only_empty and bitmap[star_x, star_y]:
            continue
        bitmap[star_x, star_y] = STATS_WHITE if (star_x + twinkle) % 4 == 0 else STATS_DIM
    if moon:
        _xmas_blit_art(bitmap, XMAS_MOON_ART, 56, 2)


def _draw_xmas_cutscene_fireplace(bitmap, elapsed):
    """A crackling fire under a mantel hung with stockings and twinkling garland."""
    frame_no = int(elapsed * 12)
    for idx, garland_x in enumerate(range(9, 56, 3)):
        color = XMAS_LIGHT_BULB_COLORS[(idx + int(elapsed * 4)) % len(XMAS_LIGHT_BULB_COLORS)]
        bitmap[garland_x, 6] = color
    for column in range(21, 43):
        reach = 11 - abs(2 * column - 63) // 3 + _xmas_noise(column, 0, frame_no) % 5 - 2
        for k in range(max(reach, 0)):
            row = 26 - k
            if row < 17:  # Stockings hang down to row 16
                break
            band = (k * 3) // max(reach, 1)
            if band == 0:
                color = STATS_WHITE if abs(2 * column - 63) < 6 and k < 2 else STATS_AMBER
            elif band == 1:
                color = STATS_ORANGE
            else:
                color = STATS_RED
            bitmap[column, row] = color
    for x0, y0, speed, phase in xmas_cutscene_seeds:
        if speed >= 6.0:
            spark_y = 25 - int(elapsed * speed * 2 + y0) % 10
            spark_x = 24 + (x0 + phase) % 16
            if 17 <= spark_y < 27:
                bitmap[spark_x, spark_y] = STATS_AMBER


def _draw_xmas_still_fireplace(bitmap):
    _xmas_rect(bitmap, 12, 9, 40, 23, STATS_DIM)
    _xmas_rect(bitmap, 19, 15, 26, 15, 0)
    _xmas_rect(bitmap, 8, 7, 48, 2, STATS_BROWN)
    _xmas_rect(bitmap, 8, 30, 48, 2, STATS_DIM)
    _xmas_rect(bitmap, 22, 28, 20, 2, STATS_BROWN)
    _xmas_rect(bitmap, 25, 27, 14, 1, STATS_DARK_RED)
    _xmas_blit_art(bitmap, XMAS_STOCKING_ART, 15, 9)
    _xmas_blit_art(bitmap, XMAS_STOCKING_ART, 29, 9)
    _xmas_blit_art(bitmap, XMAS_STOCKING_ART, 43, 9)


def _xmas_slope_y(column):
    return 9 + (column * 19) // 63


def _draw_xmas_cutscene_skiing(bitmap, elapsed):
    """A skier carves down a moonlit slope past pine trees and takes a jump."""
    _xmas_sky(bitmap, elapsed, moon=False, only_empty=True)
    skier_x = -7 + int(elapsed / XMAS_CUTSCENE_DURATION * 78)
    for column in range(0, min(max(skier_x, 0), 64)):
        bitmap[column, _xmas_slope_y(column)] = STATS_DIM
    ground = _xmas_slope_y(min(max(skier_x + 3, 0), 63))
    lift = 0
    if 33 <= skier_x < 47:
        u = (skier_x - 33) / 14.0
        lift = int(16 * u * (1 - u))
    if lift == 0:
        frame_no = int(elapsed * 12)
        for idx in range(5):
            spray_x = skier_x - 1 - idx * 2 + _xmas_noise(idx, 1, frame_no) % 2
            spray_y = ground - 1 - _xmas_noise(idx, 2, frame_no) % 3
            _xmas_set(bitmap, spray_x, spray_y, STATS_WHITE if idx % 2 else STATS_DIM)
    _xmas_blit_art(bitmap, XMAS_SKIER_ART, skier_x, ground - 8 - lift)


def _draw_xmas_still_skiing(bitmap):
    _xmas_blit_art(bitmap, XMAS_MOON_ART, 56, 2)
    for column in range(64):
        surface = _xmas_slope_y(column)
        bitmap[column, surface] = STATS_WHITE
        bitmap[column, surface + 1] = STATS_WHITE
        for row in range(surface + 2, 32):
            if (column + row * 3) % 7 == 0:
                bitmap[column, row] = STATS_DIM
    for tree_x in (4, 15, 27, 47, 57):
        _xmas_blit_art(bitmap, XMAS_SMALL_TREE_ART, tree_x, _xmas_slope_y(tree_x + 2) - 6)


def _draw_xmas_cutscene_cocoa(bitmap, elapsed):
    """A steaming mug of cocoa with bobbing marshmallows and a candy cane."""
    bob = int(elapsed * 3)
    for idx, mallow_x in enumerate((8, 12, 16)):
        mallow_y = 12 + (1 if (bob + idx) % 2 else 0)
        _xmas_rect(bitmap, mallow_x, mallow_y, 3, 2, STATS_WHITE)
    stripe = int(elapsed * 6)
    for row in range(6, 14):
        bitmap[20, row] = STATS_RED if (row + stripe) % 4 < 2 else STATS_WHITE
    for hook_x, hook_y in ((20, 5), (19, 4), (18, 4), (17, 5), (17, 6)):
        bitmap[hook_x, hook_y] = STATS_RED if (hook_x + hook_y + stripe) % 4 < 2 else STATS_WHITE
    rise = int(elapsed * 6)
    for stream, base_x in enumerate((9, 14)):
        for row in range(1, 11):
            if (row + rise + stream) % 5 == 0:
                continue
            sway = XMAS_WOBBLE[(row + rise + stream * 3) % 8]
            bitmap[base_x + sway, row] = STATS_DIM if row < 6 else STATS_WHITE


def _draw_xmas_still_cocoa(bitmap):
    _xmas_rect(bitmap, 6, 13, 18, 16, STATS_RED)
    _xmas_rect(bitmap, 6, 13, 18, 1, STATS_WHITE)
    _xmas_rect(bitmap, 7, 14, 16, 2, STATS_BROWN)
    _xmas_rect(bitmap, 6, 20, 18, 1, STATS_WHITE)
    _xmas_blit_art(bitmap, XMAS_SNOWFLAKE_ART, 13, 22)
    _xmas_rect(bitmap, 24, 16, 4, 9, STATS_RED)
    _xmas_rect(bitmap, 25, 18, 2, 5, 0)
    _xmas_rect(bitmap, 4, 29, 23, 1, STATS_WHITE)
    _xmas_rect(bitmap, 6, 30, 19, 1, STATS_DIM)
    _draw_xmas_centered(bitmap, chart_header_font, "HOT", 46, 8, STATS_RED)
    _draw_xmas_centered(bitmap, chart_header_font, "COCOA", 46, 18, STATS_AMBER)


def _draw_xmas_cutscene_snowman(bitmap, elapsed):
    """A snowman builds itself, gets a hat and scarf, and waves."""
    _draw_xmas_cutscene_snow(bitmap, elapsed)
    _xmas_rect(bitmap, 0, 29, 64, 3, STATS_WHITE)
    base_x = -8 + int(min(elapsed / 0.8, 1.0) * 28)
    _xmas_circle(bitmap, base_x, 23, 5, STATS_WHITE)
    if elapsed >= 0.8:
        middle_y = -6 + int(min((elapsed - 0.8) / 0.45, 1.0) * 20)
        _xmas_circle(bitmap, 20, middle_y, 4, STATS_WHITE)
    if elapsed >= 1.3:
        head_y = -4 + int(min((elapsed - 1.3) / 0.4, 1.0) * 11)
        _xmas_circle(bitmap, 20, head_y, 3, STATS_WHITE)
    if elapsed >= 1.7:
        hat_y = -4 + int(min((elapsed - 1.7) / 0.4, 1.0) * 4)
        _xmas_blit_art(bitmap, XMAS_TOP_HAT_ART, 17, hat_y)
    if elapsed >= 2.1:
        bitmap[19, 6] = 0
        bitmap[21, 6] = 0
        bitmap[22, 7] = STATS_ORANGE
        bitmap[23, 7] = STATS_ORANGE
        _xmas_rect(bitmap, 17, 10, 7, 1, STATS_RED)
        bitmap[22, 11] = STATS_RED
        bitmap[22, 12] = STATS_RED
        bitmap[20, 13] = 0
        bitmap[20, 16] = 0
        for step in range(5):
            _xmas_set(bitmap, 15 - step, 14 - step // 2, STATS_BROWN)
        waving = int(elapsed * 4) % 2
        for step in range(5):
            _xmas_set(bitmap, 25 + step, (14 - step) if waving else (14 - step // 2), STATS_BROWN)
    if elapsed >= 2.4:
        shiver = 1 if int(elapsed * 10) % 2 else 0
        _draw_xmas_centered(bitmap, chart_header_font, "BRRR!", 46 + shiver, 10, STATS_CYAN)


def _draw_xmas_cutscene_aurora(bitmap, elapsed):
    """Northern lights ripple over a snowy cabin with glowing windows."""
    _xmas_sky(bitmap, elapsed, moon=False, only_empty=True)
    frame_no = int(elapsed * 12)
    phase_a = elapsed * 1.6
    phase_b = elapsed * 0.9
    for column in range(0, 64, 2):
        # One wave height per two columns: half the sin() calls, still smooth on the panel.
        # center stays within 4..12, so every row below is inside the panel.
        center = 8 + int(3 * math.sin(column * 0.18 + phase_a) + 1.5 * math.sin(column * 0.07 - phase_b))
        _xmas_rect(bitmap, column, center - 1, 2, 3, STATS_GREEN)
        bitmap[column, center - 2] = STATS_CYAN
        bitmap[column + 1, center - 2] = STATS_CYAN
        if _xmas_noise(column, 3, frame_no) % 8:
            bitmap[column, center - 3] = STATS_PURPLE
        if _xmas_noise(column + 1, 3, frame_no) % 8:
            bitmap[column + 1, center - 3] = STATS_PURPLE
        if center + 2 < 14:  # The cabin roof starts at row 14
            bitmap[column, center + 2] = STATS_PINE
            bitmap[column + 1, center + 2] = STATS_PINE
    if (frame_no // 3) % 4 == 0:
        _xmas_rect(bitmap, 40, 22, 3, 3, STATS_ORANGE)
    rise = elapsed * 6
    for puff in range(5):
        height = (rise + puff * 3.5) % 16
        puff_y = 13 - int(height)
        puff_x = 46 + int(height / 3) + XMAS_WOBBLE[(puff + int(rise)) % 8]
        _xmas_set(bitmap, puff_x, puff_y, STATS_DIM)
        _xmas_set(bitmap, puff_x + 1, puff_y, STATS_DIM)


def _draw_xmas_still_aurora(bitmap):
    _xmas_rect(bitmap, 0, 27, 64, 5, STATS_WHITE)
    _xmas_blit_art(bitmap, XMAS_PINE_ART, 1, 17)
    _xmas_blit_art(bitmap, XMAS_PINE_ART, 8, 18)
    _xmas_blit_art(bitmap, XMAS_CABIN_ART, 36, 14)


def _draw_xmas_cutscene_skating(bitmap, elapsed):
    """A skater glides figure-eights on a frozen pond and leaves a trail."""
    frame_no = int(elapsed * 6)
    for glint_x, glint_y in ((14, 18), (25, 23), (38, 16), (50, 21), (31, 26)):
        if (glint_x + frame_no) % 5 == 0:
            bitmap[glint_x, glint_y] = STATS_WHITE
    speed = 6.2832 / XMAS_CUTSCENE_DURATION
    for back in range(1, 26):
        t = elapsed - back * 0.05
        if t < 0:
            break
        trail_x = 31 + int(20 * math.sin(speed * t))
        trail_y = 22 + int(5 * math.sin(2 * speed * t))
        _xmas_set(bitmap, trail_x, trail_y, STATS_DIM)
    skater_x = 31 + int(20 * math.sin(speed * elapsed))
    skater_y = 22 + int(5 * math.sin(2 * speed * elapsed))
    heading_left = math.cos(speed * elapsed) < 0
    _xmas_blit_art(bitmap, XMAS_SKATER_ART, skater_x - 2, skater_y - 7, flip=heading_left)


def _draw_xmas_still_skating(bitmap):
    for tree_x in (2, 12, 22, 32, 42, 52):
        _xmas_blit_art(bitmap, XMAS_SMALL_TREE_ART, tree_x + 2, 1)
    for column in range(64):
        dx = (column - 31.5) / 29.0
        inside = 1.0 - dx * dx
        if inside <= 0:
            continue
        half = int(9 * inside ** 0.5)
        _xmas_set(bitmap, column, 20 - half, STATS_CYAN)
        _xmas_set(bitmap, column, 20 + half, STATS_CYAN)


def _draw_xmas_cutscene_gingerbread(bitmap, elapsed):
    """Three gingerbread people dance a kick line."""
    _draw_xmas_cutscene_snow(bitmap, elapsed)
    beat = int(elapsed * 5)
    for idx, left_x in enumerate((4, 26, 48)):
        frame = XMAS_GINGERBREAD_FRAMES[(beat + idx) % 2]
        hop = 1 if (beat + idx) % 2 else 0
        _xmas_blit_art(bitmap, frame, left_x + (1 if idx == 2 else 0), 13 - hop)


def _draw_xmas_still_gingerbread(bitmap):
    for column in range(64):
        bitmap[column, 29 + (column % 4 == 1 or column % 4 == 2)] = STATS_WHITE


def _draw_xmas_cutscene_bells(bitmap, elapsed):
    """Two golden bells swing under a red bow: DING, DONG."""
    swing = (-2, -1, 0, 1, 2, 1, 0, -1)
    tick = int(elapsed * 8) % 8
    tilt = swing[tick]
    _xmas_blit_art(bitmap, XMAS_BOW_ART, 29, 0)
    for side, center_x, bell_tilt in ((0, 20, tilt), (1, 44, -tilt)):
        knot_x = 30 if side == 0 else 34
        for row in range(4, 8):
            ribbon_x = knot_x + ((center_x - knot_x) * (row - 3)) // 4
            _xmas_set(bitmap, ribbon_x, row, STATS_RED)
        for row_idx, row_pixels in enumerate(XMAS_BELL_ART):
            shift = (bell_tilt * row_idx) // 4
            for col_idx, pixel_ch in enumerate(row_pixels):
                color_idx = XMAS_ART_COLORS.get(pixel_ch, 0)
                if color_idx:
                    _xmas_set(bitmap, center_x - 5 + col_idx + shift, 8 + row_idx, color_idx)
        _xmas_circle(bitmap, center_x + (bell_tilt * 9) // 4 - bell_tilt, 18, 1, STATS_BROWN)
    if tick < 4:
        _draw_xmas_centered(bitmap, chart_header_font, "DING", 16, 23, STATS_AMBER)
    else:
        _draw_xmas_centered(bitmap, chart_header_font, "DONG", 48, 23, STATS_AMBER)
    sparkle = int(elapsed * 6)
    for spark_x, spark_y in ((7, 9), (32, 12), (57, 8), (31, 20), (4, 18), (60, 17)):
        if (spark_x + sparkle) % 3 == 0:
            bitmap[spark_x, spark_y] = STATS_WHITE


def _draw_xmas_cutscene_lights(bitmap, elapsed):
    """Two swags of chasing Christmas lights frame a seasons greeting."""
    chase = int(elapsed * 6)
    for swag in (0, 1):
        for column in range(2, 64, 5):
            wire_y = _xmas_light_wire_y(swag, column)
            bulb = column // 5
            if (bulb + chase) % 3 == 0:
                color = STATS_DIM
            else:
                color = XMAS_LIGHT_BULB_COLORS[(bulb + swag * 2) % len(XMAS_LIGHT_BULB_COLORS)]
            top = wire_y + 1 if swag == 0 else wire_y - 2
            _xmas_rect(bitmap, column, top, 2, 2, color)
    _draw_xmas_centered(
        bitmap, chart_header_font, "GREETINGS", 32, 16, STATS_RED if chase % 2 else STATS_GREEN
    )


def _xmas_light_wire_y(swag, column):
    sag = int(4 * (1 - ((column - 31.5) / 31.5) ** 2))
    return (1 + sag) if swag == 0 else (30 - sag)


def _draw_xmas_still_lights(bitmap):
    for swag in (0, 1):
        for column in range(64):
            bitmap[column, _xmas_light_wire_y(swag, column)] = STATS_PINE
    _draw_xmas_centered(bitmap, chart_header_font, "SEASONS", 32, 8, STATS_WHITE)


def _xmas_snowball_at(start, from_left, elapsed, flight=0.9):
    """Return (x, y) of a thrown snowball, or None before/after its flight."""
    u = (elapsed - start) / flight
    if u < 0 or u > 1:
        return None
    x = 14 + int(35 * u) if from_left else 49 - int(35 * u)
    return x, 15 - int(40 * u * (1 - u))


def _draw_xmas_cutscene_snowballs(bitmap, elapsed):
    """Two snow forts trade snowballs until two collide mid-air."""
    left_duck = 0
    right_duck = 0
    throws = (
        (0.2, True, False), (1.2, False, False), (2.2, True, False),
        (3.1, False, False), (4.2, True, True), (4.2, False, True),
        (5.6, True, False), (6.5, False, False),
    )
    for start, from_left, mid_air in throws:
        position = _xmas_snowball_at(start, from_left, elapsed)
        collide = mid_air and elapsed - start >= 0.45
        if position is not None and not collide:
            _xmas_rect(bitmap, position[0], position[1], 2, 2, STATS_WHITE)
            if elapsed - start > 0.6:
                if from_left:
                    right_duck = 2
                else:
                    left_duck = 2
        if not mid_air and position is None and 0 < elapsed - start - 0.9 < 0.35:
            splat_x = 50 if from_left else 13
            frame_no = int(elapsed * 12)
            for idx in range(8):
                _xmas_set(
                    bitmap,
                    splat_x + _xmas_noise(idx, 5, frame_no) % 5 - 2,
                    16 + _xmas_noise(idx, 6, frame_no) % 4,
                    STATS_WHITE if idx % 2 else STATS_DIM,
                )
    burst = elapsed - 4.65
    if 0 <= burst < 0.9:
        radius = int(burst * 10)
        for idx in range(10):
            angle = idx * 0.628
            _xmas_set(bitmap, 31 + int(radius * math.cos(angle)), 7 + int(radius * math.sin(angle) * 0.6), STATS_WHITE)
    _xmas_blit_art(bitmap, XMAS_KID_ART, 6, 14 + left_duck)
    _xmas_blit_art(bitmap, XMAS_KID_BLUE_ART, 53, 14 + right_duck)
    _xmas_rect(bitmap, 2, 19, 12, 1, STATS_WHITE)
    _xmas_rect(bitmap, 50, 19, 12, 1, STATS_WHITE)


def _draw_xmas_still_snowballs(bitmap):
    _xmas_rect(bitmap, 0, 28, 64, 4, STATS_WHITE)
    for fort_x in (2, 50):
        _xmas_rect(bitmap, fort_x, 19, 12, 9, STATS_WHITE)
        _xmas_rect(bitmap, fort_x, 21, 12, 1, STATS_DIM)
        _xmas_rect(bitmap, fort_x, 24, 12, 1, STATS_DIM)


def _draw_xmas_cutscene_cookies(bitmap, elapsed):
    """Cookies and milk left out for Santa disappear bite by bite."""
    # Santa eats the cookies right to left: two bites each, then only crumbs
    for idx, (cookie_x, cookie_y) in enumerate(((13, 20), (24, 19), (35, 20))):
        # Nine bites spread over the scene, leaving a moment of crumbs at the end
        bite_every = max((XMAS_CUTSCENE_DURATION - 1.25) / 9, 0.3)
        stage = int(max(elapsed - 0.5, 0.0) / bite_every) - (2 - idx) * 3
        stage = max(0, min(stage, 3))
        if stage >= 3:
            for crumb_dx, crumb_dy in ((-3, 4), (0, 3), (2, 4), (4, 3)):
                bitmap[cookie_x + crumb_dx, cookie_y + crumb_dy] = STATS_AMBER if crumb_dx % 2 else STATS_BROWN
            continue
        _xmas_circle(bitmap, cookie_x, cookie_y, 5, STATS_AMBER)
        for chip_dx, chip_dy in ((-2, -2), (2, -1), (-1, 2), (3, 2), (0, 0)):
            bitmap[cookie_x + chip_dx, cookie_y + chip_dy] = STATS_BROWN
        if stage >= 1:
            _xmas_circle(bitmap, cookie_x + 5, cookie_y - 3, 2, 0)
        if stage >= 2:
            _xmas_circle(bitmap, cookie_x + 5, cookie_y + 2, 2, 0)
    _xmas_rect(bitmap, 8, 25, 32, 1, STATS_WHITE)  # Plate rim in front of the cookies
    level = 11 + int(min(elapsed / XMAS_CUTSCENE_DURATION, 1.0) * 13)
    _xmas_rect(bitmap, 49, level, 8, 28 - level, STATS_WHITE)


def _draw_xmas_still_cookies(bitmap):
    _draw_xmas_centered(bitmap, chart_header_font, "FOR SANTA", 32, 1, STATS_AMBER)
    _xmas_rect(bitmap, 8, 25, 32, 1, STATS_WHITE)
    _xmas_rect(bitmap, 5, 26, 38, 1, STATS_WHITE)
    _xmas_rect(bitmap, 7, 27, 34, 1, STATS_DIM)
    _xmas_rect(bitmap, 48, 9, 1, 19, STATS_DIM)
    _xmas_rect(bitmap, 57, 9, 1, 19, STATS_DIM)
    _xmas_rect(bitmap, 48, 28, 10, 1, STATS_DIM)


def _draw_xmas_cutscene_bitcoin(bitmap, elapsed):
    """A present shakes, its lid pops off, and a bitcoin rises out of it."""
    shake = (-1, 0, 1, 0)[int(elapsed * 16) % 4] if elapsed < 1.2 else 0
    if elapsed >= 1.5:
        coin_y = 26 - int(min((elapsed - 1.5) / 0.8, 1.0) * 14)
        _xmas_circle(bitmap, 32, coin_y, 7, STATS_ORANGE)
        _xmas_blit_art(bitmap, XMAS_BITCOIN_ART, 29, coin_y - 4)
        if elapsed >= 2.3:
            radius = 9 + int((elapsed - 2.3) * 8) % 4
            for idx in range(8):
                angle = idx * 0.785 + 0.39
                color = STATS_AMBER if idx % 2 else STATS_WHITE
                _xmas_set(bitmap, 32 + int(radius * math.cos(angle)), coin_y + int(radius * math.sin(angle)), color)
    _xmas_rect(bitmap, 20 + shake, 18, 24, 14, STATS_RED)
    _xmas_rect(bitmap, 30 + shake, 18, 4, 14, STATS_AMBER)
    _xmas_rect(bitmap, 20 + shake, 23, 24, 2, STATS_AMBER)
    lid_t = max(elapsed - 1.2, 0.0)
    lid_x = 18 + shake + int(lid_t * 30)
    lid_y = 14 - int(lid_t * 40)
    if lid_y > -8:
        _xmas_rect(bitmap, lid_x, lid_y, 28, 4, STATS_RED)
        _xmas_rect(bitmap, lid_x + 12, lid_y, 4, 4, STATS_AMBER)
        _xmas_blit_art(bitmap, XMAS_LID_BOW_ART, lid_x + 11, lid_y - 3)
    if elapsed >= 2.6:
        _draw_xmas_centered(bitmap, chart_loading_font, "STACK", 12, 8, STATS_WHITE)
        _draw_xmas_centered(bitmap, chart_loading_font, "SATS", 52, 8, STATS_AMBER)


def _draw_xmas_still_sleigh(bitmap):
    _xmas_blit_art(bitmap, XMAS_MOON_ART, 56, 2)
    _xmas_rect(bitmap, 0, 31, 64, 1, STATS_WHITE)


def _draw_xmas_still(bitmap, kind):
    """Draw the parts of a cut scene that never move."""
    if kind == "sleigh":
        _draw_xmas_still_sleigh(bitmap)
    elif kind == "fireplace":
        _draw_xmas_still_fireplace(bitmap)
    elif kind == "skiing":
        _draw_xmas_still_skiing(bitmap)
    elif kind == "cocoa":
        _draw_xmas_still_cocoa(bitmap)
    elif kind == "aurora":
        _draw_xmas_still_aurora(bitmap)
    elif kind == "skating":
        _draw_xmas_still_skating(bitmap)
    elif kind == "gingerbread":
        _draw_xmas_still_gingerbread(bitmap)
    elif kind == "lights":
        _draw_xmas_still_lights(bitmap)
    elif kind == "snowballs":
        _draw_xmas_still_snowballs(bitmap)
    elif kind == "cookies":
        _draw_xmas_still_cookies(bitmap)


def _xmas_start_frame(bitmap, kind):
    """Clear the frame to the scene's still parts: one blit of a cached copy when possible."""
    if kind not in XMAS_BACKGROUND_SCENES:
        bitmap.fill(0)
        return
    tools = _xmas_tools()
    if tools is None:
        bitmap.fill(0)
        _draw_xmas_still(bitmap, kind)
        return
    background = xmas_background_cache.get(kind)
    if background is None:
        background = _xmas_new_bitmap(64, 32)
        _draw_xmas_still(background, kind)
        xmas_background_cache[kind] = background
    tools.blit(bitmap, background, 0, 0)


def _step_xmas_cutscene(current_time):
    global xmas_cutscene_last_frame, xmas_cutscene_started_ns
    if network_stats_bitmap is None or xmas_cutscene_kind is None or xmas_cutscene_seeds is None:
        return False
    now_ns = _xmas_now_ns(current_time)
    if not _xmas_frame_due(xmas_cutscene_last_frame, now_ns, XMAS_CUTSCENE_FRAME_INTERVAL):
        return False
    stats = xmas_cutscene_stats
    if stats is not None and xmas_cutscene_last_frame is not None:
        stats[3] = max(stats[3], now_ns - xmas_cutscene_last_frame)
    xmas_cutscene_last_frame = now_ns
    if xmas_cutscene_started_ns is None:
        xmas_cutscene_started_ns = _xmas_anchor_ns(now_ns, current_time)
    elapsed = max((now_ns - xmas_cutscene_started_ns) / 1000000000, 0.0)
    # Draw the whole frame with auto-refresh off, then push it once: no half-drawn frames
    _xmas_set_refresh_hold(True)
    bitmap = network_stats_bitmap
    _xmas_start_frame(bitmap, xmas_cutscene_kind)
    if xmas_cutscene_kind == "sleigh":
        _draw_xmas_cutscene_sleigh(bitmap, elapsed)
    elif xmas_cutscene_kind == "presents":
        _draw_xmas_cutscene_presents(bitmap, elapsed)
    elif xmas_cutscene_kind == "santa":
        _draw_xmas_cutscene_santa(bitmap, elapsed)
    elif xmas_cutscene_kind == "fireplace":
        _draw_xmas_cutscene_fireplace(bitmap, elapsed)
    elif xmas_cutscene_kind == "skiing":
        _draw_xmas_cutscene_skiing(bitmap, elapsed)
    elif xmas_cutscene_kind == "cocoa":
        _draw_xmas_cutscene_cocoa(bitmap, elapsed)
    elif xmas_cutscene_kind == "snowman":
        _draw_xmas_cutscene_snowman(bitmap, elapsed)
    elif xmas_cutscene_kind == "aurora":
        _draw_xmas_cutscene_aurora(bitmap, elapsed)
    elif xmas_cutscene_kind == "skating":
        _draw_xmas_cutscene_skating(bitmap, elapsed)
    elif xmas_cutscene_kind == "gingerbread":
        _draw_xmas_cutscene_gingerbread(bitmap, elapsed)
    elif xmas_cutscene_kind == "bells":
        _draw_xmas_cutscene_bells(bitmap, elapsed)
    elif xmas_cutscene_kind == "lights":
        _draw_xmas_cutscene_lights(bitmap, elapsed)
    elif xmas_cutscene_kind == "snowballs":
        _draw_xmas_cutscene_snowballs(bitmap, elapsed)
    elif xmas_cutscene_kind == "cookies":
        _draw_xmas_cutscene_cookies(bitmap, elapsed)
    elif xmas_cutscene_kind == "bitcoin":
        _draw_xmas_cutscene_bitcoin(bitmap, elapsed)
    else:
        _draw_xmas_cutscene_blizzard(bitmap, elapsed)
    drawn_ns = _xmas_now_ns(current_time) if stats is not None else 0
    _xmas_push_frame()
    if stats is not None:
        draw_ns = drawn_ns - now_ns
        push_ns = _xmas_now_ns(current_time) - drawn_ns
        stats[0] += 1
        stats[1] += draw_ns
        stats[2] = max(stats[2], draw_ns)
        stats[4] += push_ns
        stats[5] = max(stats[5], push_ns)
    return True


def xmas_animating():
    """True while a Christmas animation wants a fast main-loop cadence."""
    if not XMAS_ENABLED:
        return False
    if display_mode == "christmas" or display_mode == XMAS_CUTSCENE_MODE:
        return True
    return (
        display_mode == "dashboard"
        and xmas_in_season
        and XMAS_DASHBOARD_SNOW
        and xmas_snow_grid is not None
    )


def step_xmas(current_time):
    """Advance the Christmas screen or dashboard snowfall without blocking."""
    if not XMAS_ENABLED:
        return False
    if display_mode == "christmas":
        return _step_xmas_screen(current_time)
    if display_mode == XMAS_CUTSCENE_MODE:
        return _step_xmas_cutscene(current_time)
    if xmas_refresh_held:
        _xmas_set_refresh_hold(False)
    if display_mode == "dashboard":
        return _step_xmas_dashboard_snow(current_time)
    return False


def render_network_stats(mode):
    """Render the active network-stats screen into the shared bitmap when changed."""
    global network_stats_render_key
    if mode == "halving":
        render_key = ("halving", last_displayed_block_height)
    elif mode == "mempool":
        render_key = ("mempool", mempool_fees)
    elif mode == "difficulty":
        render_key = ("difficulty", difficulty_data)
    elif mode == "btc history":
        history_event = get_today_btc_history_event()
        render_key = ("btc history", history_event)
    elif mode == "block 1m":
        render_key = ("block 1m", last_displayed_block_height)
    elif mode == "hashrate":
        render_key = ("hashrate", hashrate_data)
    elif mode == "lightning":
        render_key = ("lightning", lightning_data)
    elif mode == "zap stats":
        active_zaps = _active_zap_stats()
        render_key = ("zap stats", active_zaps)
    elif mode == "zap alert":
        active_alert = _active_zap_alert()
        render_key = ("zap alert", active_alert)
    elif mode == "all time high":
        ath_price = _active_ath_price(time.monotonic())
        render_key = ("all time high", ath_price)
    elif mode == "us debt":
        render_key = ("us debt", us_debt_data)
    elif mode == "btc gold":
        gold_spot = gold_data[0] if gold_data else None
        render_key = ("btc gold", last_displayed_btc_price, gold_spot, last_displayed_block_height)
    elif mode == "btc history table":
        render_key = (
            "btc history table",
            last_displayed_btc_price,
            tuple(sorted(btc_historical_prices.items())) if btc_historical_prices else None,
        )
    elif mode == "btc gold history":
        avail_years = _available_btc_gold_history_years(btc_historical_prices, gold_data)
        active_year = (
            avail_years[btc_gold_history_cycle_idx % len(avail_years)]
            if avail_years
            else None
        )
        render_key = (
            "btc gold history",
            active_year,
            last_displayed_btc_price,
            gold_data[0] if gold_data else None,
            btc_historical_prices.get(active_year) if (btc_historical_prices and active_year) else None,
        )
    elif mode == "supply":
        render_key = ("supply", last_displayed_block_height)
    elif mode == "sats usd":
        render_key = (
            "sats usd",
            last_displayed_btc_price,
            btc_historical_prices.get(1) if btc_historical_prices else None,
            btc_historical_prices.get(4) if btc_historical_prices else None,
        )
    elif mode == "obituaries":
        render_key = (
            "obituaries",
            obituary_active,
            obituary_total,
            OBITUARY_QUOTE_TICKER_ENABLED,
            obituary_shown_count,
        )
    elif mode == "christmas":
        xmas_today = _xmas_today()
        render_key = ("christmas", display_mode_started, xmas_today)
    elif mode == XMAS_CUTSCENE_MODE:
        render_key = (XMAS_CUTSCENE_MODE, display_mode_started)
    else:
        return
    if render_key == network_stats_render_key:
        return
    if mode == "halving":
        render_halving_screen(last_displayed_block_height)
    elif mode == "mempool":
        render_mempool_screen(mempool_fees)
    elif mode == "difficulty":
        render_difficulty_screen(difficulty_data)
    elif mode == "btc history":
        render_btc_history_screen(history_event)
    elif mode == "block 1m":
        render_block_1m_screen(last_displayed_block_height)
    elif mode == "hashrate":
        render_hashrate_screen(hashrate_data)
    elif mode == "lightning":
        render_lightning_screen(lightning_data)
    elif mode == "zap stats":
        render_zap_stats_screen(active_zaps)
    elif mode == "zap alert":
        render_zap_alert_screen(active_alert)
    elif mode == "all time high":
        render_ath_screen(ath_price)
    elif mode == "us debt":
        render_us_debt_screen(us_debt_data)
    elif mode == "btc gold":
        render_btc_gold_screen(last_displayed_btc_price, gold_data, last_displayed_block_height)
    elif mode == "btc history table":
        render_btc_price_history_screen(last_displayed_btc_price, btc_historical_prices)
    elif mode == "btc gold history":
        if active_year is not None:
            render_btc_gold_history_screen(
                last_displayed_btc_price, btc_historical_prices, gold_data, active_year
            )
    elif mode == "supply":
        render_supply_screen(last_displayed_block_height)
    elif mode == "sats usd":
        render_sats_usd_screen(last_displayed_btc_price, btc_historical_prices)
    elif mode == "obituaries":
        render_obituary_screen(obituary_active, obituary_total)
    elif mode == "christmas":
        render_xmas_screen(xmas_today)
    elif mode == XMAS_CUTSCENE_MODE:
        start_xmas_cutscene()
    network_stats_render_key = render_key


def update_display_mode(current_time):
    global display_mode, display_mode_started, fear_greed_visible, chart_visible
    global network_stats_visible, ath_pending_interrupt, btc_gold_history_cycle_idx
    global obituary_shown_count
    global zap_active_alert, network_stats_render_key
    global xmas_cutscene_next, xmas_cutscene_kind

    if xmas_skip_mode_check(current_time):
        return
    gauge_ready = FEAR_GREED_ENABLED and fear_greed_value is not None
    chart_ready = conf_display_chart_enabled and (
        price_chart_count > 0
        or PRICE_CHART_PHOTO_MODE and len(PRICE_CHART_PHOTO_PRICES) > 0
    )
    btc_price_ok = _parse_displayed_price_float(last_displayed_btc_price) is not None
    block_height_ok = (
        last_displayed_block_height is not None and last_displayed_block_height > 0
    )
    halving_ready = HALVING_ENABLED and block_height_ok
    mempool_ready = MEMPOOL_ENABLED and mempool_fees is not None
    difficulty_ready = DIFFICULTY_ENABLED and difficulty_data is not None
    history_ready = get_today_btc_history_event() is not None
    block_1m_ready = _block_1m_state(last_displayed_block_height) is not None
    hashrate_ready = HASHRATE_ENABLED and hashrate_data is not None
    lightning_ready = LIGHTNING_ENABLED and lightning_data is not None
    zap_stats_ready = _active_zap_stats() is not None
    zap_alert_preview_ready = (
        ZAP_ENABLED and ZAP_PREVIEW_ALERT is not None and _active_zap_alert() is not None
    )
    zap_alert_duration = max(int(ZAP_ALERT_DURATION), 1)
    ath_ready = _active_ath_price(current_time) is not None
    us_debt_ready = US_DEBT_ENABLED and us_debt_data is not None and us_debt_data[0] is not None
    btc_gold_ready = (
        BTC_GOLD_ENABLED
        and btc_price_ok
        and gold_data is not None
        and gold_data[0] is not None
        and gold_data[0] > 0
    )
    btc_price_history_ready = (
        BTC_PRICE_HISTORY_ENABLED
        and btc_price_ok
        and bool(btc_historical_prices)
    )
    btc_gold_history_ready = (
        BTC_GOLD_HISTORY_ENABLED
        and btc_price_ok
        and gold_data is not None
        and gold_data[0] is not None
        and gold_data[0] > 0
        and len(_available_btc_gold_history_years(btc_historical_prices, gold_data)) > 0
    )
    supply_ready = SUPPLY_ENABLED and block_height_ok
    sats_usd_ready = SATS_USD_ENABLED and btc_price_ok
    obituary_ready = OBITUARY_ENABLED and obituary_active is not None
    obituary_duration = _obituary_screen_duration(obituary_active) if obituary_ready else max(int(OBITUARY_SHOW_FOR), 1)
    xmas_ready = update_xmas_season(current_time) and network_stats_bitmap is not None

    # Thematic 4-chapter order:
    # 1. Celebrations -> 2. Market & Price -> 3. Sound Money & Macro -> 4. Network & Milestones
    feature_schedule = (
        ("all time high", ath_ready, max(int(ATH_SHOW_FOR), 1)),
        ("christmas", xmas_ready, max(int(XMAS_SHOW_FOR), 1)),
        ("24h chart", chart_ready, max(int(conf_display_chart_duration), 1)),
        ("fear & greed", gauge_ready, max(int(FEAR_GREED_SHOW_FOR), 1)),
        ("btc history table", btc_price_history_ready, max(int(BTC_PRICE_HISTORY_SHOW_FOR), 1)),
        ("sats usd", sats_usd_ready, max(int(SATS_USD_SHOW_FOR), 1)),
        ("btc gold", btc_gold_ready, max(int(BTC_GOLD_SHOW_FOR), 1)),
        ("btc gold history", btc_gold_history_ready, max(int(BTC_GOLD_HISTORY_SHOW_FOR), 1)),
        ("us debt", us_debt_ready, max(int(US_DEBT_SHOW_FOR), 1)),
        ("supply", supply_ready, max(int(SUPPLY_SHOW_FOR), 1)),
        ("halving", halving_ready, max(int(HALVING_SHOW_FOR), 1)),
        ("block 1m", block_1m_ready, max(int(BLOCK_1M_SHOW_FOR), 1)),
        ("mempool", mempool_ready, max(int(MEMPOOL_SHOW_FOR), 1)),
        ("difficulty", difficulty_ready, max(int(DIFFICULTY_SHOW_FOR), 1)),
        ("hashrate", hashrate_ready, max(int(HASHRATE_SHOW_FOR), 1)),
        ("lightning", lightning_ready, max(int(LIGHTNING_SHOW_FOR), 1)),
        ("zap stats", zap_stats_ready, max(int(ZAP_SHOW_FOR), 1)),
        ("btc history", history_ready, max(int(BTC_HISTORY_SHOW_FOR), 1)),
        ("obituaries", obituary_ready, obituary_duration),
    )
    total_feature_duration = sum(
        duration for _, ready, duration in feature_schedule if ready
    )
    dashboard_duration = max(
        int(FEAR_GREED_SHOW_EVERY) - total_feature_duration,
        max(int(DASHBOARD_MIN_SHOW_FOR), 1),
    )
    elapsed = current_time - display_mode_started
    next_mode = display_mode

    if PRICE_CHART_PHOTO_MODE and chart_ready:
        next_mode = "24h chart"
    elif FEAR_GREED_PHOTO_MODE and gauge_ready:
        next_mode = "fear & greed"
    elif ZAP_PHOTO_MODE and zap_stats_ready:
        next_mode = "zap stats"
    elif zap_alert_preview_ready:
        next_mode = "zap alert"
    elif ath_pending_interrupt and ath_ready:
        if display_mode == "zap alert" and zap_active_alert is not None:
            zap_pending_alerts.insert(0, zap_active_alert)
            zap_active_alert = None
        ath_pending_interrupt = False
        next_mode = "all time high"
        if display_mode == "all time high":
            display_mode_started = current_time
    elif display_mode == "zap alert":
        if not ZAP_ENABLED or not ZAP_ALERT_ENABLED or zap_active_alert is None:
            zap_active_alert = None
            next_mode = "dashboard"
        elif elapsed >= zap_alert_duration:
            if zap_pending_alerts:
                zap_active_alert = zap_pending_alerts.pop(0)
                display_mode_started = current_time
                network_stats_render_key = None
                render_network_stats("zap alert")
            else:
                zap_active_alert = None
                next_mode = "dashboard"
    elif (
        ZAP_ENABLED
        and ZAP_ALERT_ENABLED
        and zap_pending_alerts
        and display_mode != "all time high"
    ):
        zap_active_alert = zap_pending_alerts.pop(0)
        next_mode = "zap alert"
    elif display_mode == XMAS_CUTSCENE_MODE:
        if elapsed >= XMAS_CUTSCENE_DURATION or not xmas_in_season:
            next_mode = xmas_cutscene_next or "dashboard"
    elif display_mode == "dashboard":
        ticker_hold_active = (
            last_ticker_finished is not None
            and last_ticker_finished >= display_mode_started
            and (current_time - last_ticker_finished) < DASHBOARD_POST_TICKER_HOLD
        )
        if elapsed >= dashboard_duration and not ticker_hold_active:
            for mode_name, ready, _ in feature_schedule:
                if ready:
                    next_mode = mode_name
                    break
    else:
        current_index = None
        for idx, (mode_name, ready, duration) in enumerate(feature_schedule):
            if mode_name == display_mode:
                current_index = idx
                if not ready or elapsed >= duration:
                    next_mode = "dashboard"
                    for next_name, next_ready, _ in feature_schedule[idx + 1 :]:
                        if next_ready:
                            next_mode = next_name
                            break
                break
        if current_index is None:
            next_mode = "dashboard"

    if (
        next_mode != display_mode
        and display_mode != XMAS_CUTSCENE_MODE
        and _xmas_cutscene_wanted(display_mode, next_mode)
    ):
        xmas_cutscene_next = next_mode
        next_mode = XMAS_CUTSCENE_MODE

    if next_mode != display_mode:
        if display_mode == XMAS_CUTSCENE_MODE:
            _xmas_log_cutscene_stats(current_time)
            xmas_cutscene_kind = None
        if display_mode == "btc gold history":
            btc_gold_history_cycle_idx += 1
        elif display_mode == "obituaries":
            obituary_shown_count += 1
            _pick_next_obituary()
        display_mode = next_mode
        display_mode_started = current_time
        fear_greed_visible = display_mode == "fear & greed"
        chart_visible = display_mode == "24h chart"
        network_stats_visible = display_mode in (
            "halving",
            "mempool",
            "difficulty",
            "btc history",
            "block 1m",
            "hashrate",
            "lightning",
            "zap stats",
            "zap alert",
            "all time high",
            "us debt",
            "btc gold",
            "btc history table",
            "btc gold history",
            "supply",
            "sats usd",
            "obituaries",
            "christmas",
            XMAS_CUTSCENE_MODE,
        )
        if fear_greed_visible:
            render_fear_greed_gauge()
        elif chart_visible:
            render_price_chart()
        elif network_stats_visible:
            render_network_stats(display_mode)
        timed_print("Display mode:", display_mode)

    if fear_greed_grid is not None:
        fear_greed_grid.hidden = not fear_greed_visible
    price_chart_grid.hidden = not chart_visible
    if network_stats_grid is not None:
        network_stats_grid.hidden = not network_stats_visible
    for layer in matrixportal.display.root_group:
        if (
            layer is not fear_greed_grid
            and layer is not price_chart_grid
            and layer is not network_stats_grid
            and layer is not xmas_snow_grid
        ):
            layer.hidden = display_mode != "dashboard"
    if xmas_snow_grid is not None:
        xmas_snow_grid.hidden = not (
            display_mode == "dashboard" and xmas_in_season and XMAS_DASHBOARD_SNOW
        )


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
    xmas_prof_mark(0)
    current_time = time.monotonic()
    # Network fetches block for seconds; let a running cut scene finish first
    hold_fetches = xmas_hold_fetches()

    if not hold_fetches:
        maybe_backfill_chart_history(current_time)

    # Fetch market data periodically
    if not hold_fetches and (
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
            now_mono = time.monotonic()
            record_chart_price(btc_price, now_mono)
            record_btc_ath_price(btc_price, now_mono)
            # Update display if the values have changed
            if btc_price != last_displayed_btc_price:
                matrixportal.set_text(f"{btc_price}", PRICE_TEXT_INDEX)
                last_displayed_btc_price = btc_price
                if display_mode in (
                    "btc gold",
                    "btc history table",
                    "btc gold history",
                    "sats usd",
                ):
                    render_network_stats(display_mode)
            if block_height != last_displayed_block_height:
                matrixportal.set_text(f"{block_height}", BLOCKHEIGHT_TEXT_INDEX)
                last_displayed_block_height = block_height
                if display_mode in ("halving", "block 1m", "supply"):
                    render_network_stats(display_mode)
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
    if not hold_fetches:
        update_fear_greed(current_time)
        update_mempool_fees(current_time)
        update_difficulty_adjustment(current_time)
        update_hashrate_stats(current_time)
        update_lightning_stats(current_time)
        update_zap_stats(current_time)
        update_btc_ath(current_time)
        update_us_debt_stats(current_time)
        update_gold_stats(current_time)
        update_btc_historical_prices(current_time)
        update_obituary_data(current_time)
    update_night_dimming(current_time)
    current_time = time.monotonic()
    xmas_prof_mark(1)
    update_display_mode(current_time)
    xmas_prof_mark(2)
    step_obituary_ticker(current_time)
    step_xmas(current_time)
    xmas_prof_mark(3)
    # **Conditional Display: Ticker or Time**
    if conf_display_ticker_enabled and display_mode == "dashboard":
        # Check if it's time to fetch and scroll the ticker
        if current_time - last_ticker_update >= conf_api_ticker_refresh_interval:
            # Fetch and set the ticker message
            new_ticker_message = fetch_ticker_data()
            if new_ticker_message:
                ticker_message = reconcile_ticker_message(new_ticker_message)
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
            # Snow can't animate during the blocking scroll, so hide it until the scroll ends
            if xmas_snow_grid is not None:
                xmas_snow_grid.hidden = True
            # Scroll the ticker text (blocking call)
            matrixportal.scroll_text(conf_display_ticker_speed)
            ticker_finished_time = time.monotonic()
            last_ticker_update = ticker_finished_time
            last_ticker_finished = ticker_finished_time

            # **Re-display the time after scrolling**
            if conf_display_enable_clock:
                update_time_display(force=True)
                last_time_update = ticker_finished_time  # Reset time update timer
    if conf_display_enable_clock and display_mode == "dashboard":
        # If we've just re‑enabled (current_time_display was cleared),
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
    if not hold_fetches and current_time - last_settings_fetch >= api_settings_refresh_interval:
        fetch_cloud_settings()
        update_night_dimming(current_time, force=True)
        last_settings_fetch = current_time
    # Check for garbage collection
    if not hold_fetches:
        maybe_collect_garbage(current_time)

    # Periodic OTA check
    if not hold_fetches and OTA_ENABLED and (current_time - last_ota_check) >= OTA_CHECK_INTERVAL:
        check_for_update_and_stage()
        last_ota_check = current_time

    loop_sleep = device_button_check_interval
    if (
        display_mode == "obituaries"
        and OBITUARY_QUOTE_TICKER_ENABLED
        and conf_display_ticker_speed > 0
        and conf_display_ticker_speed < loop_sleep
    ):
        loop_sleep = conf_display_ticker_speed
    xmas_prof_mark(4)
    if xmas_animating():
        # Sleep only until the next animation frame is due
        frame_wait = xmas_next_frame_delay(time.monotonic())
        if frame_wait < loop_sleep:
            loop_sleep = frame_wait
    time.sleep(loop_sleep)
