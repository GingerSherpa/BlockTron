# BlockTron
BlockTron Code Repo to power BlockTron LED dashboard

Designed for Adafruit CircuitPython 9.2.7 on 2025-04-01; Adafruit MatrixPortal S3 with ESP32S3

# VS Code Setup
- Install VS Code
- Install VS Code Extension "CircuitPython" by joedevivo

# General CircuitPython Setup
- Pull down Version 9.x Adafuit CircuitPython libraries from https://circuitpython.org/libraries
- Unpack the bundle zip file
- Create a "lib" folder under the project's "Source" folder
- From the bundle folder, copy all dependent libraries (folder) from the "lib" subfolder into the project's "lib" folder. Note: To find dependnecies, see "import" references at top of each script
- Install the IDE to interact with the device: https://codewith.mu/
- Create the following configuration files and their configurations under ./Source directory:
    - `"settings.toml"` and populate configurations below with the appropriate SSID and password:

  ```toml
  CIRCUITPY_WIFI_SSID = "<Your Local SSID>" 
  CIRCUITPY_WIFI_PASSWORD = "<Your SSID Password>"
  ```

    - `"device_keys.json"` with the specific device configurations (Template below) and their values (See product owner):

  ```json
  {
    "deviceId": "<deviceId>",
    "apiKey": "<apiKey>"
  }
  ```

# Connect The Device
- Plug in the device to your PC. 
- Start up Mu IDE. If prompted to select mode, select "CircuitPython".

# Dev Deployment in VS Code
- Go to command palette and type "Tasks: Run Tasks"
- Select or Type "Deploy to CircuitPython Device"

# Display Rotation
The firmware cycles through the dashboard (120 seconds), 24-hour BTC price chart
(40 seconds), and Fear & Greed gauge (20 seconds), then repeats. One shared
rotation keeps the gauge and chart sequential rather than overlapping. Dashboard
layers, including the clock and ticker, are hidden during both full-screen views.
If a feature is disabled or has no data, its slot returns to the dashboard.
Slow network requests can extend a view, but do not skip the next view.

`FEAR_GREED_SHOW_EVERY = 180` controls the nominal full-cycle length;
`FEAR_GREED_SHOW_FOR = 20` controls the gauge duration. Photo mode is off by
default; set `FEAR_GREED_PHOTO_MODE = True` to hold the gauge on screen.
The gauge defaults to CoinMarketCap's intraday index (`FEAR_GREED_SOURCE = "cmc"`)
with automatic fallback to Alternative.me (`FEAR_GREED_FALLBACK_ENABLED = True`);
set `FEAR_GREED_SOURCE = "alternative"` to prefer Alternative.me as primary.

The chart reuses the original 48 half-hour OHLC buckets. Without a backfill
endpoint configured, it starts with one live price after each reboot and fills
its rolling daily window over time (stored in RAM only). While history is
accumulating from the right edge, a muted `LOADING 24H` notice is drawn in the
bottom-left corner and automatically hides once the incoming chart gets within
3 pixels of the text.
The original filled-area layout has a white price header on the left and a
signed percentage on the right, above the chart. Area fill is optional and off
by default; when enabled, it is dimmer than the bright outline.
The live line and optional fill are green when the latest close is at or above
the first open in the displayed window, and red when below. Zero change stays
green, matching the percentage header. Until a full day
has accumulated, that direction covers only the history since startup.
The line view initially shows a single point until another half-hour bucket is
recorded. Gaps shorter than a day carry the previous close forward; a gap of a
day or longer resets the window.

The cloud settings endpoint can override these chart defaults:

```json
{
  "conf_display_chart_enabled": true,
  "conf_display_chart_style": "line",
  "conf_display_chart_fill_enabled": false,
  "conf_display_chart_duration": 40,
  "api_chart_history_url": ""
}
```

Setting `api_chart_history_url` (either in `Source/code.py` or via cloud
settings) enables a one-time, non-fatal boot backfill hook. The device POSTs
`{"device_id", "device_key", "buckets": 48, "bucket_seconds": 1800}` and
accepts up to 48 oldest-to-newest prices or OHLC buckets (either a JSON list or
an object under `"buckets"`, `"candles"`, `"history"`, or `"prices"`). If
unset or unavailable, the device falls back cleanly to live accumulation with
the bottom-left loading notice.

Use `"candles"` instead of `"line"` for 24 aggregated hourly candles.
Set `"conf_display_chart_fill_enabled": true` to shade beneath the line; this
does not change candle rendering. The setting accepts JSON booleans.
Unchanged chart data is not cleared and redrawn on each price fetch. In photo
mode, live price updates still accumulate in history without redrawing the
unchanged sample. Changes to chart data, style, or fill trigger a redraw.
`PRICE_CHART_PHOTO_MODE` is off in the saved firmware. Temporarily enabling it
at runtime holds an illustrative 48-point chart around $54,200 with roughly
+1% change. These sample prices never enter live history; restarting the saved
firmware restores normal rotation and live data.

The ticker is configured by `conf_api_ticker_refresh_interval` (120 seconds by
default) and only scrolls on the dashboard. If due during a full-screen view,
it waits for the dashboard. Scrolling is blocking, so a scroll that runs past
the dashboard deadline delays the next view until it finishes rather than
overlapping or skipping that view. This can make the effective ticker interval
longer than two minutes.

Additional full-screen modes rotate cleanly inside the same shared display
scheduler (each has a dedicated `*_ENABLED` toggle and `*_SHOW_FOR` duration in
`Source/code.py`):
- **Block 1,000,000 Countdown & Celebration** (`BLOCK_1M_ENABLED = True`): uses
  the live block height (no extra API requests) to display remaining blocks and
  estimated days/hours until block `1,000,000`, switches to a framed
  `MILLIONTH BLOCK` celebration card for blocks `1,000,000..1,000,999`, and
  automatically retires once height reaches `1,001,000`.
- **Hashrate + 30-Day Sparkline** (`HASHRATE_ENABLED = True`): polls
  `mempool.space/api/v1/mining/hashrate/1m` every hour to show current network
  hashrate (auto-scaling from `EH/S` to `ZH/S` at `1000 EH/s`), difficulty in
  `T`, 30-day percent change, and a 30-point sparkline.
- **Lightning Network Stats** (`LIGHTNING_ENABLED = True`): polls
  `mempool.space/api/v1/lightning/statistics/latest` every hour to display
  public BTC capacity, node count, and channel count. mempool.space's servers can
  return snapshots of very different ages, so an older snapshot never replaces a
  newer one, and the title shows the snapshot date (e.g. `LN AUG 30 2026`) when
  it is more than `LIGHTNING_STALE_DAYS` (3) days old.
  - **Optional Amboss feed**: add your own [Amboss API key](https://docs.amboss.tech/developer)
    to `"settings.toml"` and restart the device to use Amboss's hourly data instead:

    ```toml
    AMBOSS_API_KEY = "<Your Amboss API key>"
    ```

    Amboss counts only active nodes and channels, so those totals are lower than
    mempool.space's. If Amboss is unavailable, the screen keeps the last good data
    and does not fall back to mempool.space.
  - **Permission required**: Amboss does not allow commercial use of its free APIs
    without its approval. Get that approval before enabling this feed on devices you
    sell, and never ship a key on a device or commit one to the repo.
- **ALL TIME HIGH Celebration** (`ATH_ENABLED = True`): tracks Bitcoin's USD
  all-time high via CoinGecko (with CoinPaprika fallback and a hardcoded floor
  of `$126,080`). When live spot price breaks the tracked ATH, it immediately
  interrupts the display (with anti-spam hysteresis) and keeps an `"ALL TIME
  HIGH"` celebration card in rotation for 24 hours showing the bold comma-less
  price (auto-scaling cleanly from 6-figure to 7-figure and compact `M` values).
  Set `ATH_PREVIEW_PRICE` to preview the screen on demand.
- **Nostr Zap Counter & Live Zap Notifier** (`ZAP_ENABLED = True`): supply your
  Nostr `npub` in `Source/settings.toml` (preferred):

  ```toml
  ZAP_OWNER_NPUB = "npub1..."
  ```

  You can also supply or update it via cloud settings (`conf_zap_owner_npub`,
  `conf_display_zap_enabled`, `conf_display_zap_alert_enabled`,
  `conf_zap_stats_range` in `"24h" | "7d" | "30d"`) or `ZAP_OWNER_NPUB` in
  `Source/code.py`. When no `npub` is configured, the screen is skipped cleanly.
  With a valid `npub`, the device polls [zap.observer](https://zap.observer)
  (`/api/p/{npub}` and `/api/feed`, at most once per 90s with a 60s floor per
  API guidance) to rotate a 64x32 Zap Counter screen (received sats, zap count,
  and latest zap) and immediately interrupt into a framed
  `NEW ZAP!` alert card whenever a fresh zap arrives (existing zaps are seeded
  silently on boot). Set `ZAP_PHOTO_MODE = True` or
  `ZAP_PREVIEW_ALERT = (2100, "CHESTER", "GM")` to preview either screen without a
  live `npub`. Zap data provided by `zap.observer`.

Run the firmware rotation and renderer tests with
`python3 -m unittest discover -s emulator/tests -v`.

# Important Identifiers
- microconstroller.nvm has a few flags:
  - Index 0:
    - 0: Normal mode
    - 1: Active Download (set usb to readonly)
    - 2: Pending Verify
    - 3: Swap Pending (boot.py)
  - Index 1:
    - The value here is a ticker for retries in attempting to update before a rollback occurs.
