import ast
import json
import math
import random
import time as std_time
import unittest
from array import array
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


CODE_PATH = Path(__file__).resolve().parents[2] / "Source" / "code.py"
TREE = ast.parse(CODE_PATH.read_text(), filename=str(CODE_PATH))
FUNCTIONS = {
    "dim_color", "_fear_greed_zone_index",
    "_update_price_chart_palette", "_update_network_stats_palette",
    "_is_night_dim_hour", "get_target_dim_level", "apply_dim_level",
    "update_night_dimming",
    "_measure_bitmap_text", "_draw_bitmap_text", "_draw_progress_bar",
    "_halving_stats", "render_halving_screen",
    "fetch_mempool_fees", "update_mempool_fees", "render_mempool_screen",
    "fetch_difficulty_adjustment", "update_difficulty_adjustment",
    "render_difficulty_screen", "get_today_btc_history_event",
    "_draw_pixel_icon", "render_btc_history_screen",
    "_block_1m_state", "render_block_1m_screen",
    "_parse_hashrate_payload", "fetch_hashrate_stats",
    "update_hashrate_stats", "render_hashrate_screen",
    "_parse_lightning_payload", "_format_compact_count",
    "fetch_lightning_stats", "update_lightning_stats", "render_lightning_screen",
    "_parse_ath_coingecko", "_parse_ath_coinpaprika", "fetch_btc_ath",
    "update_btc_ath", "record_btc_ath_price", "_active_ath_price",
    "_format_ath_price", "render_ath_screen",
    "_draw_macro_icon", "_shift_iso_date_years", "_parse_us_debt_record",
    "fetch_us_debt_stats", "update_us_debt_stats", "_format_compact_pct",
    "_format_debt_trillions", "render_us_debt_screen",
    "_parse_gold_yahoo", "_parse_gold_coingecko", "_parse_gold_coinpaprika",
    "fetch_gold_stats", "update_gold_stats", "_supply_stats",
    "render_btc_gold_screen", "_parse_historical_btc_price",
    "fetch_btc_historical_prices", "update_btc_historical_prices",
    "_format_table_price", "render_btc_price_history_screen",
    "_available_btc_gold_history_years", "render_btc_gold_history_screen",
    "render_supply_screen", "render_sats_usd_screen",
    "_normalize_obituary_text", "_format_obituary_date", "_format_obituary_price",
    "_select_obituary_ticker_text", "_obituary_ticker_segments",
    "_measure_obituary_ticker_width", "_obituary_screen_duration",
    "_truncate_obituary_static_text", "_parse_obituary_year_counts",
    "_parse_obituary_bitcoindeaths",
    "_parse_obituary_bitcoinsdead", "fetch_obituary_batch",
    "_pick_next_obituary", "update_obituary_data",
    "_draw_obituary_ticker_band", "render_obituary_screen",
    "step_obituary_ticker",
    "_is_valid_npub", "_reset_zap_state", "_set_zap_owner_npub",
    "load_zap_owner_npub", "_fold_zap_char", "_has_ascii_alnum",
    "_sanitize_zap_label", "_truncate_bitmap_text",
    "_resolve_zap_profile_name", "_format_zap_sats",
    "_parse_zap_stats_payload", "_parse_zap_feed_payload",
    "_fetch_zap_json", "fetch_zap_stats_and_feed", "record_zap_poll_result",
    "update_zap_stats", "_active_zap_stats", "_active_zap_alert",
    "_measure_ink_bounds", "_draw_zap_icon", "render_zap_stats_screen", "render_zap_alert_screen",
    "render_network_stats",
    "_chart_index", "_append_chart_bucket", "_reset_chart_history",
    "record_chart_price", "_chart_x", "_chart_y", "_draw_chart_line",
    "_chart_candle", "_chart_close", "render_price_chart", "update_display_mode",
    "update_fear_greed",
    "_parse_cmc_fear_greed", "_parse_alternative_fear_greed",
    "_fear_greed_fetch_order", "_fetch_fear_greed_from_cmc",
    "_fetch_fear_greed_from_alternative", "fetch_fear_greed_index",
    "_chart_text_width", "_draw_chart_text", "_draw_chart_header",
    "_chart_loading_text_width", "_draw_chart_loading_text",
    "_draw_chart_loading_notice", "_render_price_chart",
    "_parse_chart_price", "_parse_chart_bucket", "seed_chart_history",
    "fetch_chart_history", "maybe_backfill_chart_history",
    "_format_fgi_title_label", "_parse_displayed_price_float",
    "reconcile_ticker_message",
    "_update_xmas_snow_palette", "_xmas_day_of_year", "_xmas_today",
    "_xmas_date_in_season", "update_xmas_season", "_xmas_days_left",
    "_draw_xmas_art", "_draw_xmas_centered", "_xmas_reset_flake",
    "render_xmas_screen", "_xmas_settle", "_step_xmas_screen",
    "_step_xmas_dashboard_snow", "xmas_animating", "step_xmas",
    "_draw_xmas_art_scaled", "_xmas_cutscene_wanted", "start_xmas_cutscene",
    "_draw_xmas_cutscene_snow", "_draw_xmas_cutscene_sleigh",
    "_draw_xmas_cutscene_presents", "_draw_xmas_cutscene_santa", "_xmas_noise",
    "_draw_xmas_cutscene_blizzard", "_step_xmas_cutscene",
    "_xmas_rect", "_xmas_circle", "_xmas_set", "_xmas_sky",
    "_draw_xmas_cutscene_fireplace", "_xmas_slope_y", "_draw_xmas_cutscene_skiing",
    "_draw_xmas_cutscene_cocoa", "_draw_xmas_cutscene_snowman",
    "_draw_xmas_cutscene_aurora", "_draw_xmas_cutscene_skating",
    "_draw_xmas_cutscene_gingerbread", "_draw_xmas_cutscene_bells",
    "_draw_xmas_cutscene_lights", "_xmas_snowball_at", "_draw_xmas_cutscene_snowballs",
    "_draw_xmas_cutscene_cookies", "_draw_xmas_cutscene_bitcoin",
    "_xmas_now_ns", "_xmas_anchor_ns", "_xmas_frame_due", "_xmas_set_refresh_hold",
    "_xmas_push_frame", "_xmas_log_cutscene_stats", "xmas_hold_fetches", "xmas_next_frame_delay",
    "xmas_prof_mark",
    "xmas_skip_mode_check", "_xmas_tools", "_xmas_new_bitmap", "_xmas_blit", "_xmas_art_sprite",
    "_xmas_blit_art", "_xmas_text_sprite", "_xmas_circle_pixels", "_xmas_light_wire_y",
    "_draw_xmas_still_fireplace", "_draw_xmas_still_skiing", "_draw_xmas_still_cocoa",
    "_draw_xmas_still_aurora", "_draw_xmas_still_skating", "_draw_xmas_still_gingerbread",
    "_draw_xmas_still_lights", "_draw_xmas_still_snowballs", "_draw_xmas_still_cookies",
    "_draw_xmas_still_sleigh", "_draw_xmas_still", "_xmas_start_frame",
}
STATE_NAMES = {
    "GLOBAL_DIM_LEVEL", "active_dim_level", "last_night_dim_check",
    "PRICE_TEXT_INDEX", "BLOCKHEIGHT_TEXT_INDEX", "MOSCOW_TEXT_INDEX",
    "STATUS_PIXEL_INDEX", "TICKER_TEXT_INDEX", "TIME_TEXT_INDEX",
    "PRICE_COLOR", "BLOCKHEIGHT_COLOR", "MOSCOW_COLOR",
    "STATUS_PIXEL_COLOR", "TICKER_COLOR", "TIME_COLOR",
    "DASHBOARD_TEXT_COLORS", "DASHBOARD_MIN_SHOW_FOR", "DASHBOARD_POST_TICKER_HOLD",
    "MONTH_ABBR", "MACRO_ICONS",
    "GAUGE_WHITE_INDEX", "GAUGE_LABEL_INDEX",
    "TICKER_SYNC_WITH_SCREENS", "TICKER_SYNC_MIN_CHART_BUCKETS",
    "conf_display_ticker_speed",
    "display_mode", "display_mode_started", "last_ticker_finished", "chart_visible",
    "fear_greed_visible", "fear_greed_value", "last_fear_greed_fetch",
    "last_displayed_btc_price", "last_displayed_block_height",
    "mempool_fees", "last_mempool_fetch",
    "difficulty_data", "last_difficulty_fetch",
    "hashrate_data", "last_hashrate_fetch",
    "lightning_data", "last_lightning_fetch",
    "btc_ath_usd", "last_ath_fetch",
    "ath_celebration_price", "ath_celebration_started",
    "ath_last_interrupt_price", "ath_last_interrupt_time",
    "ath_pending_interrupt",
    "us_debt_data", "last_us_debt_fetch",
    "gold_data", "last_gold_fetch",
    "btc_historical_prices", "last_btc_history_price_fetch",
    "btc_gold_history_cycle_idx",
    "obituary_total", "obituary_year_counts", "obituary_pool", "obituary_active",
    "obituary_shown_count", "last_obituary_fetch", "obituary_ticker_last_x",
    "zap_owner_npub", "zap_stats_data", "zap_last_received",
    "last_zap_fetch", "zap_seen_ids", "zap_seen_initialized",
    "zap_pending_alerts", "zap_active_alert",
    "network_stats_visible", "network_stats_render_key",
    "network_stats_bitmap", "network_stats_palette", "network_stats_grid",
    "local_chart_history_url", "api_chart_history_url", "device_id", "device_api_key",
}


class Bitmap:
    def __init__(self):
        self.pixels = {}
        self.clear_count = 0

    def fill(self, color):
        self.pixels.clear()
        self.clear_count += 1

    def __getitem__(self, position):
        return self.pixels.get(position, 0)

    def __setitem__(self, position, color):
        column, row = position
        if not (0 <= column < 64 and 0 <= row < 32):
            raise AssertionError(f"pixel outside display: {position}")
        self.pixels[position] = color


class FakeSpriteBitmap:
    """displayio.Bitmap stand-in for cached sprites and backgrounds."""

    def __init__(self, width, height, value_count):
        self.width = width
        self.height = height
        self.data = {}

    def __getitem__(self, position):
        return self.data.get(position, 0)

    def __setitem__(self, position, color):
        column, row = position
        if not (0 <= column < self.width and 0 <= row < self.height):
            raise AssertionError(f"pixel outside sprite: {position}")
        self.data[position] = color


def fake_bitmaptools():
    """bitmaptools stand-in that behaves like CircuitPython 9.2 on the board.

    Measured on the device: blit raises ValueError for a negative x or y and clips at the
    right and bottom edges of the destination.
    """

    def blit(dest, source, x, y, *, x1=0, y1=0, x2=None, y2=None,
             skip_source_index=None, skip_dest_index=None):
        dest_w = getattr(dest, "width", 64)
        dest_h = getattr(dest, "height", 32)
        if not 0 <= x <= dest_w:
            raise ValueError(f"x must be 0-{dest_w}")
        if not 0 <= y <= dest_h:
            raise ValueError(f"y must be 0-{dest_h}")
        x2 = source.width if x2 is None else x2
        y2 = source.height if y2 is None else y2
        for src_y in range(y1, y2):
            dest_y = y + src_y - y1
            if dest_y >= dest_h:
                break
            for src_x in range(x1, x2):
                dest_x = x + src_x - x1
                if dest_x >= dest_w:
                    break
                value = source[src_x, src_y]
                if skip_source_index is not None and value == skip_source_index:
                    continue
                dest[dest_x, dest_y] = value

    def fill_region(dest, x1, y1, x2, y2, value):
        for row in range(y1, y2):
            for column in range(x1, x2):
                dest[column, row] = value

    return SimpleNamespace(blit=blit, fill_region=fill_region)


def lit_pixels(bitmap):
    return {position: color for position, color in bitmap.pixels.items() if color}


def load_bdf_font(filename):
    glyphs = {}
    text = (CODE_PATH.parent / "fonts" / filename).read_text(encoding="latin-1")
    for block in text.split("STARTCHAR")[1:]:
        lines = block.splitlines()
        codepoint = int(next(line for line in lines if line.startswith("ENCODING ")).split()[1])
        width, height, dx, dy = map(int, next(line for line in lines if line.startswith("BBX ")).split()[1:])
        advance = int(next(line for line in lines if line.startswith("DWIDTH ")).split()[1])
        rows = lines[lines.index("BITMAP") + 1:][:height]
        pixels = {}
        for row, bits in enumerate(rows):
            encoded = int(bits, 16)
            for column in range(width):
                pixels[column, row] = bool(encoded & (1 << (len(bits) * 4 - column - 1)))
        glyphs[codepoint] = SimpleNamespace(width=width, height=height, dx=dx, dy=dy,
                                          shift_x=advance, bitmap=pixels)
    return SimpleNamespace(get_glyph=glyphs.get)


def firmware_namespace(mock_fear_greed_fetch=True):
    selected = []
    for node in TREE.body:
        if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS:
            selected.append(node)
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if (
                name.startswith((
                    "PRICE_CHART_", "FEAR_GREED_", "conf_display_chart_",
                    "NIGHT_DIM_", "HALVING_", "MEMPOOL_", "DIFFICULTY_",
                    "BLOCK_1M_", "HASHRATE_", "LIGHTNING_",
                    "STATS_", "BTC_HISTORY_", "ATH_",
                    "US_DEBT_", "BTC_GOLD_", "GOLD_",
                    "BTC_PRICE_HISTORY_", "BTC_HISTORICAL_",
                    "SUPPLY_", "SATS_USD_",
                    "OBITUARY_", "_OBITUARY_", "ZAP_",
                    "XMAS_", "xmas_",
                ))
                or name in STATE_NAMES
                or name.startswith("price_chart_")
                and name not in ("price_chart_bitmap", "price_chart_palette", "price_chart_grid")
            ):
                selected.append(node)
    namespace = {
        "array": array,
        "gc": SimpleNamespace(collect=Mock()),
        "json": json,
        "random": random,
        "math": math,
        "os": SimpleNamespace(getenv=Mock(return_value="")),
        "time": SimpleNamespace(
            monotonic=lambda: 0,
            time=lambda: 1796437000,
            mktime=std_time.mktime,
        ),
    }
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(CODE_PATH), "exec"), namespace)
    dashboard = SimpleNamespace(hidden=False)
    chart_grid = SimpleNamespace(hidden=True)
    gauge_grid = SimpleNamespace(hidden=True)
    stats_grid = SimpleNamespace(hidden=True)
    namespace.update(
        price_chart_bitmap=Bitmap(),
        price_chart_palette=[0] * 9,
        fear_greed_palette=[0] * 7,
        network_stats_bitmap=Bitmap(),
        network_stats_palette=[0] * (len(namespace["STATS_COLORS"]) + 1),
        chart_header_font=load_bdf_font("5x8-lean.bdf"),
        chart_loading_font=load_bdf_font("4x6-lean.bdf"),
        big_number_font=load_bdf_font("Arial-Bold-12.bdf"),
        price_chart_grid=chart_grid,
        fear_greed_grid=gauge_grid,
        network_stats_grid=stats_grid,
        fear_greed_value=13,
        get_local_time_struct=Mock(
            return_value=SimpleNamespace(tm_year=2026, tm_mon=6, tm_mday=15, tm_hour=14, tm_min=0)
        ),
        matrixportal=SimpleNamespace(
            display=SimpleNamespace(root_group=[dashboard, chart_grid, gauge_grid, stats_grid]),
            set_text=Mock(),
            set_text_color=Mock(),
            network=SimpleNamespace(requests=SimpleNamespace(post=Mock(), get=Mock())),
        ),
        render_fear_greed_gauge=Mock(),
        timed_print=Mock(),
    )
    if mock_fear_greed_fetch:
        namespace["fetch_fear_greed_index"] = Mock(return_value=13)
    namespace["_update_price_chart_palette"](namespace["active_dim_level"])
    namespace["_update_network_stats_palette"](namespace["active_dim_level"])
    return namespace


class PriceHistoryTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()

    def test_records_ohlc_and_rolls_the_daily_window(self):
        firmware = self.firmware
        record = firmware["record_chart_price"]
        record(100, 0)
        record(110, 10)
        record(90, 20)
        self.assertEqual(tuple(firmware[f"price_chart_{name}"][0]
                               for name in ("open", "high", "low", "close")),
                         (100, 110, 90, 90))
        for bucket in range(1, 49):
            record(100 + bucket, bucket * 1800)
        self.assertEqual(firmware["price_chart_count"], 48)
        self.assertEqual(firmware["price_chart_close"][firmware["_chart_index"](0)], 101)
        self.assertEqual(firmware["price_chart_close"][firmware["_chart_index"](47)], 148)

    def test_gaps_fill_from_last_close_and_long_gap_resets(self):
        firmware = self.firmware
        record = firmware["record_chart_price"]
        record(100, 0)
        record(120, 5400)
        self.assertEqual(list(firmware["price_chart_close"][:4]), [100, 100, 100, 120])
        record(200, 5400 + 86400)
        self.assertEqual(firmware["price_chart_count"], 1)
        self.assertEqual(firmware["price_chart_close"][0], 200)

    def test_line_and_candles_render_within_panel(self):
        firmware = self.firmware
        firmware["conf_display_chart_fill_enabled"] = True
        for bucket in range(48):
            pair = bucket // 2
            rises = pair % 2 == 0
            price = 100 + pair + (5 if rises == (bucket % 2 == 1) else 0)
            firmware["record_chart_price"](price, bucket * 1800)
        firmware["render_price_chart"]()
        self.assertEqual(set(firmware["price_chart_bitmap"].pixels.values()), {2, 4, 6})
        firmware["conf_display_chart_style"] = "candles"
        firmware["render_price_chart"]()
        self.assertEqual(set(firmware["price_chart_bitmap"].pixels.values()), {2, 3, 4})

    def test_empty_single_point_and_flat_history(self):
        firmware = self.firmware
        for style in ("line", "candles"):
            firmware["conf_display_chart_style"] = style
            firmware["render_price_chart"]()
            for bucket in range(48):
                firmware["record_chart_price"](100, bucket * 1800)
                firmware["render_price_chart"]()
            self.assertTrue(firmware["price_chart_bitmap"].pixels)
            firmware["_reset_chart_history"]()
            firmware["price_chart_bucket_started"] = None

    def test_line_color_tracks_window_direction(self):
        firmware = self.firmware
        loading_color = firmware["PRICE_CHART_LOADING_COLOR_INDEX"]
        for prices, expected in (((100, 120), 2), ((120, 100), 3), ((100, 100), 2)):
            firmware["_reset_chart_history"]()
            firmware["price_chart_bucket_started"] = None
            for bucket, price in enumerate(prices):
                firmware["record_chart_price"](price, bucket * 1800)
            firmware["render_price_chart"]()
            graph = {
                color for (_, row), color in firmware["price_chart_bitmap"].pixels.items()
                if row >= 9 and color != loading_color
            }
            self.assertEqual(graph, {expected})

    def test_photo_chart_does_not_pollute_live_history(self):
        firmware = self.firmware
        loading_color = firmware["PRICE_CHART_LOADING_COLOR_INDEX"]
        self.assertFalse(firmware["PRICE_CHART_PHOTO_MODE"])
        firmware["PRICE_CHART_PHOTO_MODE"] = True
        firmware["record_chart_price"](54000, 0)
        firmware["render_price_chart"]()
        self.assertEqual(firmware["price_chart_count"], 1)
        self.assertEqual(firmware["price_chart_close"][0], 54000)
        self.assertEqual(set(firmware["price_chart_bitmap"].pixels.values()), {2, 4})
        self.assertGreater(len(firmware["price_chart_bitmap"].pixels), 48)
        firmware["PRICE_CHART_PHOTO_MODE"] = False
        firmware["render_price_chart"]()
        graph = {
            position: color for position, color in firmware["price_chart_bitmap"].pixels.items()
            if position[1] >= 9 and color != loading_color
        }
        self.assertEqual(graph, {(62, 30): 2})

    def test_header_and_area_match_original_layout(self):
        firmware = self.firmware
        firmware["conf_display_chart_fill_enabled"] = True
        firmware["PRICE_CHART_PHOTO_MODE"] = True
        firmware["render_price_chart"]()
        pixels = firmware["price_chart_bitmap"].pixels
        self.assertTrue(any(column < 32 and row < 8 and color == 4
                            for (column, row), color in pixels.items()))
        self.assertTrue(any(column > 32 and row < 8 and color == 2
                            for (column, row), color in pixels.items()))
        self.assertFalse(any(row == 8 or row == 31 for _, row in pixels))
        for (column, row), color in pixels.items():
            if row >= 9:
                self.assertIn(color, (2, 6))
                for lower_row in range(row + 1, 31):
                    self.assertIn(pixels.get((column, lower_row)), (2, 6))

    def test_header_uses_open_and_compacts_large_prices(self):
        firmware = self.firmware
        firmware["_draw_chart_text"] = Mock()
        firmware["_draw_chart_header"](100000, 103000)
        calls = firmware["_draw_chart_text"].call_args_list
        self.assertEqual(calls[0].args[:2], ("103000", 1))
        self.assertEqual(calls[1].args[0], "+3.0%")
        firmware["_draw_chart_header"](1000000, 900000)
        self.assertEqual(firmware["_draw_chart_text"].call_args.args[0], "-10.0%")

    def test_header_has_one_pixel_top_padding_without_clipping(self):
        firmware = self.firmware
        for text, tight in (("54200", False), ("+1.0%", True), ("-3.8%", True)):
            firmware["price_chart_bitmap"].fill(0)
            firmware["_draw_chart_text"](text, 1, 4, tight)
            pixels = firmware["price_chart_bitmap"].pixels
            self.assertEqual(min(row for _, row in pixels), 1)
            self.assertEqual(max(row for _, row in pixels), 6)
            for character in text:
                firmware["price_chart_bitmap"].fill(0)
                firmware["_draw_chart_text"](character, 1, 4, tight)
                glyph = firmware["chart_header_font"].get_glyph(ord(character))
                expected_pixels = 7 if tight and character == "%" else sum(glyph.bitmap.values())
                self.assertEqual(len(firmware["price_chart_bitmap"].pixels), expected_pixels)

    def test_falling_area_and_intraday_open_determine_direction(self):
        firmware = self.firmware
        loading_color = firmware["PRICE_CHART_LOADING_COLOR_INDEX"]
        firmware["conf_display_chart_fill_enabled"] = True
        firmware["record_chart_price"](110, 0)
        firmware["record_chart_price"](100, 1)
        firmware["record_chart_price"](105, 1800)
        firmware["_draw_chart_header"] = Mock(wraps=firmware["_draw_chart_header"])
        firmware["render_price_chart"]()
        firmware["_draw_chart_header"].assert_called_once_with(110, 105)
        pixels = firmware["price_chart_bitmap"].pixels
        self.assertTrue(any(row < 8 and color == 3 for (_, row), color in pixels.items()))
        graph_colors = {
            color for (_, row), color in pixels.items()
            if row >= 9 and color != loading_color
        }
        self.assertEqual(graph_colors, {3, 7})

    def test_fill_defaults_off_and_toggle_preserves_outline_and_header(self):
        firmware = self.firmware
        self.assertFalse(firmware["conf_display_chart_fill_enabled"])
        firmware["PRICE_CHART_PHOTO_MODE"] = True
        firmware["render_price_chart"]()
        outline = dict(firmware["price_chart_bitmap"].pixels)
        self.assertEqual(set(outline.values()), {2, 4})
        firmware["conf_display_chart_fill_enabled"] = True
        firmware["render_price_chart"]()
        filled = firmware["price_chart_bitmap"].pixels
        self.assertGreater(len(filled), len(outline))
        self.assertEqual({position: filled[position] for position in outline}, outline)
        firmware["conf_display_chart_fill_enabled"] = False
        firmware["render_price_chart"]()
        self.assertEqual(firmware["price_chart_bitmap"].pixels, outline)

    def test_zero_net_change_keeps_header_line_and_fill_green(self):
        firmware = self.firmware
        loading_color = firmware["PRICE_CHART_LOADING_COLOR_INDEX"]
        firmware["conf_display_chart_fill_enabled"] = True
        for price, timestamp in ((100, 0), (120, 1800), (100, 3600)):
            firmware["record_chart_price"](price, timestamp)
        firmware["render_price_chart"]()
        pixels = firmware["price_chart_bitmap"].pixels
        self.assertEqual(
            {color for (_, row), color in pixels.items() if row >= 9 and color != loading_color},
            {2, 6},
        )
        self.assertEqual({color for (_, row), color in pixels.items() if row < 9}, {2, 4})

    def test_unchanged_live_data_skips_clear_but_changes_and_rollovers_redraw(self):
        firmware = self.firmware
        firmware["chart_visible"] = True
        bitmap = firmware["price_chart_bitmap"]
        firmware["record_chart_price"](100, 0)
        self.assertEqual(bitmap.clear_count, 1)
        firmware["record_chart_price"](100, 30)
        firmware["render_price_chart"]()
        self.assertEqual(bitmap.clear_count, 1)
        firmware["record_chart_price"](110, 60)
        self.assertEqual(bitmap.clear_count, 2)
        firmware["record_chart_price"](110, 1800)
        self.assertEqual(bitmap.clear_count, 3)
        firmware["record_chart_price"](110, 1800 + 86400)
        self.assertEqual(bitmap.clear_count, 4)
        firmware["conf_display_chart_style"] = "candles"
        firmware["render_price_chart"]()
        self.assertEqual(bitmap.clear_count, 5)

    def test_photo_data_stays_static_while_live_history_updates(self):
        firmware = self.firmware
        firmware["PRICE_CHART_PHOTO_MODE"] = True
        firmware["chart_visible"] = True
        firmware["render_price_chart"]()
        bitmap = firmware["price_chart_bitmap"]
        original = dict(bitmap.pixels)
        for price, timestamp in ((100, 0), (110, 30), (120, 1800)):
            firmware["record_chart_price"](price, timestamp)
        self.assertEqual(bitmap.clear_count, 1)
        self.assertEqual(bitmap.pixels, original)
        self.assertEqual(firmware["price_chart_close"][1], 120)
        firmware["conf_display_chart_style"] = "candles"
        firmware["render_price_chart"]()
        self.assertEqual(bitmap.clear_count, 1)
        firmware["PRICE_CHART_PHOTO_MODE"] = False
        firmware["render_price_chart"]()
        self.assertEqual(bitmap.clear_count, 2)

    def test_empty_history_invalidates_cached_chart(self):
        firmware = self.firmware
        firmware["record_chart_price"](100, 0)
        firmware["render_price_chart"]()
        firmware["_reset_chart_history"]()
        firmware["render_price_chart"]()
        self.assertFalse(firmware["price_chart_bitmap"].pixels)

    def test_fill_toggle_does_not_change_candles(self):
        firmware = self.firmware
        firmware["conf_display_chart_style"] = "candles"
        for price, timestamp in ((100, 0), (110, 1800), (105, 3600)):
            firmware["record_chart_price"](price, timestamp)
        firmware["render_price_chart"]()
        candles = dict(firmware["price_chart_bitmap"].pixels)
        firmware["conf_display_chart_fill_enabled"] = True
        firmware["render_price_chart"]()
        self.assertEqual(firmware["price_chart_bitmap"].pixels, candles)

    def test_cloud_fill_setting_accepts_booleans_and_preserves_defaults(self):
        function = next(node for node in TREE.body
                        if isinstance(node, ast.FunctionDef) and node.name == "fetch_cloud_settings")
        compiled = compile(ast.Module(body=[function], type_ignores=[]), str(CODE_PATH), "exec")
        for initial, settings, expected in (
            (False, {}, False),
            (False, {"conf_display_chart_fill_enabled": True}, True),
            (True, {"conf_display_chart_fill_enabled": False}, False),
            (True, {}, True),
            (False, {"conf_display_chart_fill_enabled": "true"}, False),
            (True, {"conf_display_chart_fill_enabled": None}, True),
            (False, {"conf_display_chart_fill_enabled": 1}, False),
        ):
            with self.subTest(settings=settings, initial=initial):
                namespace = firmware_namespace()
                for statement in function.body:
                    if isinstance(statement, ast.Global):
                        for name in statement.names:
                            namespace.setdefault(name, 1)
                response = Mock(status_code=200)
                response.json.return_value = settings
                namespace["settings_url"] = "https://example.test/settings"
                namespace["matrixportal"].network = SimpleNamespace(fetch=Mock(return_value=response))
                namespace["conf_display_chart_fill_enabled"] = initial
                exec(compiled, namespace)
                namespace["fetch_cloud_settings"]()
                self.assertEqual(namespace["conf_display_chart_fill_enabled"], expected)
                self.assertEqual(namespace["api_failure_count"], 1)
                namespace["timed_print"].assert_any_call("Cloud settings have been updated.")
                response.close.assert_called_once_with()

    def test_loading_notice_shows_on_one_line_until_chart_approaches(self):
        firmware = self.firmware
        loading_color = firmware["PRICE_CHART_LOADING_COLOR_INDEX"]
        firmware["record_chart_price"](54000, 0)
        firmware["render_price_chart"]()
        pixels = firmware["price_chart_bitmap"].pixels
        notice_pixels = {pos for pos, color in pixels.items() if color == loading_color}
        self.assertTrue(notice_pixels)
        self.assertEqual(min(col for col, _ in notice_pixels), 1)
        self.assertEqual(max(col for col, _ in notice_pixels), 43)
        self.assertEqual(min(row for _, row in notice_pixels), 26)
        self.assertEqual(max(row for _, row in notice_pixels), 30)

        # Still visible with clean clearance at 11 buckets (left_x = 49)
        for bucket in range(1, 11):
            firmware["record_chart_price"](54000 + bucket * 10, bucket * 1800)
        firmware["render_price_chart"]()
        self.assertIn(loading_color, firmware["price_chart_bitmap"].pixels.values())

        # Automatically hides once chart reaches left_x = 47 (12 buckets)
        firmware["record_chart_price"](54300, 11 * 1800)
        firmware["render_price_chart"]()
        self.assertNotIn(loading_color, firmware["price_chart_bitmap"].pixels.values())

    def test_loading_notice_hides_in_photo_mode_and_candle_overlap(self):
        firmware = self.firmware
        loading_color = firmware["PRICE_CHART_LOADING_COLOR_INDEX"]
        firmware["PRICE_CHART_PHOTO_MODE"] = True
        firmware["render_price_chart"]()
        self.assertNotIn(loading_color, firmware["price_chart_bitmap"].pixels.values())

        firmware["PRICE_CHART_PHOTO_MODE"] = False
        firmware["conf_display_chart_style"] = "candles"
        for bucket in range(4):
            firmware["record_chart_price"](54000 + bucket * 20, bucket * 1800)
        firmware["render_price_chart"]()
        self.assertIn(loading_color, firmware["price_chart_bitmap"].pixels.values())

        for bucket in range(4, 14):
            firmware["record_chart_price"](54000 + bucket * 20, bucket * 1800)
        firmware["render_price_chart"]()
        self.assertNotIn(loading_color, firmware["price_chart_bitmap"].pixels.values())

    def test_seed_chart_history_accepts_prices_ohlc_and_envelopes(self):
        firmware = self.firmware
        loading_color = firmware["PRICE_CHART_LOADING_COLOR_INDEX"]
        # Plain price list longer than 48 keeps newest 48 buckets
        loaded = firmware["seed_chart_history"](list(range(50000, 50060)), 1000)
        self.assertEqual(loaded, 48)
        self.assertEqual(firmware["price_chart_count"], 48)
        self.assertEqual(firmware["price_chart_open"][0], 50012)
        self.assertEqual(firmware["price_chart_close"][47], 50059)
        self.assertEqual(firmware["price_chart_bucket_started"], 1000)
        firmware["render_price_chart"]()
        self.assertNotIn(loading_color, firmware["price_chart_bitmap"].pixels.values())

        # Envelope with OHLC dicts and lists normalizes high/low
        payload = {
            "buckets": [
                {"open": 100, "high": 105, "low": 110, "close": 120},
                [120, 125, 115, 118],
                {"price": "130"},
                "invalid",
            ]
        }
        loaded = firmware["seed_chart_history"](payload, 2000)
        self.assertEqual(loaded, 3)
        self.assertEqual(
            (firmware["price_chart_open"][0], firmware["price_chart_high"][0],
             firmware["price_chart_low"][0], firmware["price_chart_close"][0]),
            (100, 120, 100, 120),
        )
        self.assertEqual(firmware["price_chart_close"][2], 130)

        # Invalid payload preserves existing history
        self.assertEqual(firmware["seed_chart_history"]({"buckets": [None, -5, True]}, 3000), 0)
        self.assertEqual(firmware["price_chart_count"], 3)

    def test_backfill_hook_noops_by_default_and_runs_once_when_configured(self):
        firmware = self.firmware
        post = firmware["matrixportal"].network.requests.post
        self.assertEqual(firmware["api_chart_history_url"], "")
        self.assertEqual(firmware["maybe_backfill_chart_history"](10), 0)
        post.assert_not_called()
        self.assertFalse(firmware["price_chart_backfill_attempted"])

        response = Mock(status_code=200)
        response.json.return_value = {"prices": [53000 + i * 10 for i in range(48)]}
        post.return_value = response
        firmware["api_chart_history_url"] = "https://api.blocktron.io/chart_history"
        self.assertEqual(firmware["maybe_backfill_chart_history"](20), 48)
        self.assertEqual(firmware["price_chart_count"], 48)
        post.assert_called_once()
        response.close.assert_called_once_with()

        # Second call does not re-fetch
        self.assertEqual(firmware["maybe_backfill_chart_history"](30), 0)
        post.assert_called_once()

    def test_backfill_hook_failure_is_non_fatal(self):
        firmware = self.firmware
        firmware["api_chart_history_url"] = "https://api.blocktron.io/chart_history"
        firmware["matrixportal"].network.requests.post.side_effect = OSError("timeout")
        self.assertEqual(firmware["maybe_backfill_chart_history"](10), 0)
        self.assertTrue(firmware["price_chart_backfill_attempted"])
        self.assertEqual(firmware["price_chart_count"], 0)

    def test_cloud_settings_accepts_optional_chart_history_url(self):
        function = next(node for node in TREE.body
                        if isinstance(node, ast.FunctionDef) and node.name == "fetch_cloud_settings")
        compiled = compile(ast.Module(body=[function], type_ignores=[]), str(CODE_PATH), "exec")
        for settings, expected in (
            ({}, ""),
            ({"api_chart_history_url": " https://api.blocktron.io/history "}, "https://api.blocktron.io/history"),
            ({"api_chart_history_url": None}, ""),
            ({"api_chart_history_url": 123}, ""),
        ):
            with self.subTest(settings=settings):
                namespace = firmware_namespace()
                for statement in function.body:
                    if isinstance(statement, ast.Global):
                        for name in statement.names:
                            namespace.setdefault(name, 1)
                namespace["local_chart_history_url"] = ""
                namespace["api_chart_history_url"] = ""
                response = Mock(status_code=200)
                response.json.return_value = settings
                namespace["settings_url"] = "https://example.test/settings"
                namespace["matrixportal"].network = SimpleNamespace(fetch=Mock(return_value=response))
                exec(compiled, namespace)
                namespace["fetch_cloud_settings"]()
                self.assertEqual(namespace["api_chart_history_url"], expected)

        # Local CHART_HISTORY_URL override takes precedence over cloud settings
        namespace = firmware_namespace()
        for statement in function.body:
            if isinstance(statement, ast.Global):
                for name in statement.names:
                    namespace.setdefault(name, 1)
        namespace["local_chart_history_url"] = "https://local.example/chart/history"
        namespace["api_chart_history_url"] = ""
        response = Mock(status_code=200)
        response.json.return_value = {"api_chart_history_url": "https://other.example/history"}
        namespace["settings_url"] = "https://example.test/settings"
        namespace["matrixportal"].network = SimpleNamespace(fetch=Mock(return_value=response))
        exec(compiled, namespace)
        namespace["fetch_cloud_settings"]()
        self.assertEqual(namespace["api_chart_history_url"], "https://local.example/chart/history")


class DisplayRotationTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()
        self.firmware["HALVING_ENABLED"] = False
        self.firmware["MEMPOOL_ENABLED"] = False
        self.firmware["DIFFICULTY_ENABLED"] = False
        self.firmware["BLOCK_1M_ENABLED"] = False
        self.firmware["SUPPLY_ENABLED"] = False
        self.firmware["SATS_USD_ENABLED"] = False
        self.firmware["record_chart_price"](100, 0)

    def assert_mode(self, timestamp, expected):
        firmware = self.firmware
        firmware["update_display_mode"](timestamp)
        self.assertEqual(firmware["display_mode"], expected)
        self.assertEqual(firmware["fear_greed_visible"], expected == "fear & greed")
        self.assertEqual(firmware["chart_visible"], expected == "24h chart")
        self.assertEqual(firmware["fear_greed_grid"].hidden, expected != "fear & greed")
        self.assertEqual(firmware["price_chart_grid"].hidden, expected != "24h chart")
        self.assertEqual(firmware["matrixportal"].display.root_group[0].hidden,
                         expected != "dashboard")

    def test_sequence_repeats_every_180_seconds(self):
        for timestamp, expected in (
            (0, "dashboard"), (119.9, "dashboard"), (120, "24h chart"),
            (159.9, "24h chart"), (160, "fear & greed"), (179.9, "fear & greed"),
            (180, "dashboard"), (300, "24h chart"), (340, "fear & greed"),
            (360, "dashboard"),
        ):
            self.assert_mode(timestamp, expected)

    def test_slow_network_does_not_skip_features(self):
        self.assert_mode(200, "24h chart")
        self.assert_mode(260, "fear & greed")
        self.assert_mode(280, "dashboard")

    def test_chart_duration_override_preserves_order_and_full_cycle(self):
        self.firmware["conf_display_chart_duration"] = 30
        self.assert_mode(129, "dashboard")
        self.assert_mode(130, "24h chart")
        self.assert_mode(160, "fear & greed")
        self.assert_mode(180, "dashboard")

    def test_missing_index_skips_gauge(self):
        self.firmware["fear_greed_value"] = None
        self.assert_mode(139, "dashboard")
        self.assert_mode(140, "24h chart")
        self.assert_mode(180, "dashboard")

    def test_empty_chart_keeps_existing_gauge_cadence(self):
        self.firmware["_reset_chart_history"]()
        self.assert_mode(159, "dashboard")
        self.assert_mode(160, "fear & greed")
        self.assert_mode(180, "dashboard")

    def test_disabled_features_keep_dashboard(self):
        self.firmware["FEAR_GREED_ENABLED"] = False
        self.firmware["fear_greed_grid"] = None
        self.firmware["conf_display_chart_enabled"] = False
        self.firmware["update_display_mode"](1000)
        self.assertEqual(self.firmware["display_mode"], "dashboard")

    def test_disabling_visible_chart_advances_to_gauge(self):
        self.assert_mode(120, "24h chart")
        self.firmware["conf_display_chart_enabled"] = False
        self.assert_mode(121, "fear & greed")
        self.assert_mode(141, "dashboard")

    def test_photo_mode_is_off_by_default_and_can_be_overridden(self):
        self.assertFalse(self.firmware["FEAR_GREED_PHOTO_MODE"])
        self.firmware["FEAR_GREED_PHOTO_MODE"] = True
        self.assert_mode(0, "fear & greed")
        self.assert_mode(1000, "fear & greed")

    def test_photo_chart_holds_without_live_data_and_defers_ticker(self):
        self.firmware["_reset_chart_history"]()
        self.firmware["PRICE_CHART_PHOTO_MODE"] = True
        self.assert_mode(0, "24h chart")
        self.assert_mode(1000, "24h chart")
        self.firmware["PRICE_CHART_PHOTO_MODE"] = False
        self.assert_mode(1001, "fear & greed")
        self.assert_mode(1021, "dashboard")

    def test_new_dashboard_layers_are_hidden_during_both_features(self):
        for timestamp in (120, 160):
            self.firmware["update_display_mode"](timestamp)
            clock = SimpleNamespace(hidden=False)
            self.firmware["matrixportal"].display.root_group.append(clock)
            self.firmware["update_display_mode"](timestamp + 1)
            self.assertTrue(clock.hidden)
        self.assert_mode(180, "dashboard")
        self.assertFalse(clock.hidden)

    def test_index_refresh_does_not_change_display_mode(self):
        self.assert_mode(120, "24h chart")
        self.assert_mode(160, "fear & greed")
        self.firmware["update_fear_greed"](161)
        self.firmware["fetch_fear_greed_index"].assert_called_once_with()
        self.assertEqual(self.firmware["display_mode"], "fear & greed")

    def test_clock_and_ticker_stay_off_for_both_features(self):
        main_loop = next(node for node in TREE.body if isinstance(node, ast.While))
        branches = [node for node in main_loop.body if isinstance(node, ast.If)]
        clock_branch = next(node for node in branches
                            if ast.unparse(node.test).startswith("conf_display_enable_clock"))
        ticker_branch = next(node for node in branches
                             if ast.unparse(node.test).startswith("conf_display_ticker_enabled"))
        compiled = compile(ast.Module(body=[clock_branch], type_ignores=[]),
                           str(CODE_PATH), "exec")
        state = dict(self.firmware, conf_display_enable_clock=True,
                     conf_display_ticker_enabled=True, current_time_display="1700",
                     TIME_TEXT_INDEX=5, current_time=130, last_time_update=0,
                     update_time_display=Mock())
        for mode in ("fear & greed", "24h chart"):
            state["display_mode"] = mode
            exec(compiled, state)
            state["update_time_display"].assert_not_called()
            self.assertIsNone(state["current_time_display"])
            ticker_test = compile(ast.Expression(ticker_branch.test), str(CODE_PATH), "eval")
            self.assertFalse(eval(ticker_test, state))
        state["matrixportal"].set_text.assert_called_once_with("", 5)
        state["display_mode"] = "dashboard"
        exec(compiled, state)
        state["update_time_display"].assert_called_once_with()

    def test_main_loop_records_prices_and_rotates_with_live_updates(self):
        main_loop = next(node for node in TREE.body if isinstance(node, ast.While))
        selected = []
        def calls(node, name):
            return (
                isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id == name
            )

        for node in main_loop.body:
            if isinstance(node, ast.Assign) and ast.unparse(node) == "hold_fetches = xmas_hold_fetches()":
                selected.append(node)
            elif isinstance(node, ast.If):
                condition = ast.unparse(node.test)
                if condition.startswith(("not hold_fetches and (current_time - last_data_fetch",
                                         "conf_display_ticker_enabled",
                                         "conf_display_enable_clock")):
                    selected.append(node)
                elif condition == "not hold_fetches" and any(calls(n, "update_fear_greed") for n in node.body):
                    # Keep only the Fear & Greed update; the other feeds are not in the harness
                    selected.append(ast.copy_location(ast.If(
                        test=node.test,
                        body=[n for n in node.body if calls(n, "update_fear_greed")],
                        orelse=[],
                    ), node))
            elif calls(node, "update_display_mode"):
                selected.append(node)
        self.assertEqual(len(selected), 6)
        compiled = compile(ast.Module(body=selected, type_ignores=[]), str(CODE_PATH), "exec")
        firmware = self.firmware
        firmware.update(
            conf_api_btc_price_refresh_interval=30,
            last_data_fetch=0,
            last_displayed_btc_price=None,
            last_displayed_block_height=None,
            last_displayed_moscow_time=None,
            conf_display_enable_moscow_time=True,
            PRICE_TEXT_INDEX=0, BLOCKHEIGHT_TEXT_INDEX=1, MOSCOW_TEXT_INDEX=2,
            TIME_TEXT_INDEX=5, TICKER_TEXT_INDEX=4,
            conf_display_ticker_enabled=True,
            conf_display_enable_clock=True,
            conf_api_ticker_refresh_interval=120,
            conf_display_ticker_speed=0.03,
            last_ticker_update=0, last_time_update=0,
            current_time_display="0000", ticker_message=None,
            update_time_display=Mock(),
            fetch_data_from_api=Mock(return_value=(52000, 978662, 1923)),
            fetch_ticker_data=Mock(return_value="Test ticker"),
        )
        firmware["matrixportal"].scroll_text = Mock()
        for timestamp, expected in ((0, "dashboard"), (120, "24h chart"),
                                    (160, "fear & greed"), (180, "dashboard")):
            firmware["current_time"] = timestamp
            firmware["time"].monotonic = lambda: timestamp
            exec(compiled, firmware)
            self.assertEqual(firmware["display_mode"], expected)
            if expected != "dashboard":
                firmware["matrixportal"].scroll_text.assert_not_called()
        firmware["matrixportal"].scroll_text.assert_called_once_with(0.03)
        self.assertEqual(firmware["price_chart_close"][0], 52000)
        # While a cut scene plays, the loop does not fetch
        firmware["fetch_data_from_api"].reset_mock()
        firmware["display_mode"] = firmware["XMAS_CUTSCENE_MODE"]
        firmware["update_display_mode"] = Mock()
        firmware["current_time"] = 1000
        firmware["time"].monotonic = lambda: 1000
        exec(compiled, firmware)
        firmware["fetch_data_from_api"].assert_not_called()


class NetworkStatsAndNightDimTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()
        self.firmware["BLOCK_1M_ENABLED"] = False
        self.firmware["SUPPLY_ENABLED"] = False
        self.firmware["SATS_USD_ENABLED"] = False
        self.firmware["record_chart_price"](54000, 0)
        self.firmware["last_displayed_block_height"] = 978671
        self.firmware["mempool_fees"] = (4, 8, 14)
        self.firmware["difficulty_data"] = (64.3, 3.42, 720, 5.0)

    def test_six_mode_rotation_repeats_every_180_seconds(self):
        fw = self.firmware
        # 55s dashboard + 40s chart + 20s F&G + 25s halving + 20s mempool + 20s diff = 180s
        schedule = (
            (0, "dashboard"), (54.9, "dashboard"),
            (55, "24h chart"), (94.9, "24h chart"),
            (95, "fear & greed"), (114.9, "fear & greed"),
            (115, "halving"), (139.9, "halving"),
            (140, "mempool"), (159.9, "mempool"),
            (160, "difficulty"), (179.9, "difficulty"),
            (180, "dashboard"), (235, "24h chart"),
        )
        for timestamp, expected in schedule:
            fw["update_display_mode"](timestamp)
            self.assertEqual(fw["display_mode"], expected, f"at t={timestamp}")
            is_stats = expected in ("halving", "mempool", "difficulty")
            self.assertEqual(fw["network_stats_visible"], is_stats)
            self.assertEqual(fw["network_stats_grid"].hidden, not is_stats)
            self.assertEqual(
                fw["matrixportal"].display.root_group[0].hidden,
                expected != "dashboard",
            )

    def test_missing_mempool_or_difficulty_skips_cleanly(self):
        fw = self.firmware
        fw["mempool_fees"] = None
        fw["difficulty_data"] = None
        # Only chart (40) + F&G (20) + halving (25) = 85 -> dashboard = 95
        fw["update_display_mode"](94.9)
        self.assertEqual(fw["display_mode"], "dashboard")
        fw["update_display_mode"](95)
        self.assertEqual(fw["display_mode"], "24h chart")
        fw["update_display_mode"](135)
        self.assertEqual(fw["display_mode"], "fear & greed")
        fw["update_display_mode"](155)
        self.assertEqual(fw["display_mode"], "halving")
        fw["update_display_mode"](180)
        self.assertEqual(fw["display_mode"], "dashboard")

    def test_halving_stats_and_render(self):
        fw = self.firmware
        epoch, blocks_left, progress, days_left, next_subsidy = fw["_halving_stats"](978671)
        self.assertEqual(epoch, 4)
        self.assertEqual(blocks_left, 71329)
        self.assertAlmostEqual(progress, 138671 / 210000, places=5)
        self.assertEqual(days_left, 495)
        self.assertAlmostEqual(next_subsidy, 1.5625)

        fw["render_network_stats"]("halving")
        colors = set(fw["network_stats_bitmap"].pixels.values())
        self.assertTrue({fw["STATS_ORANGE"], fw["STATS_WHITE"], fw["STATS_CYAN"], fw["STATS_AMBER"]}.issubset(colors))
        clear_count = fw["network_stats_bitmap"].clear_count
        # Unchanged block height skips redraw
        fw["render_network_stats"]("halving")
        self.assertEqual(fw["network_stats_bitmap"].clear_count, clear_count)

    def test_mempool_fetch_parse_outage_and_render(self):
        fw = self.firmware
        resp_ok = Mock(status_code=200)
        resp_ok.json.return_value = {"hourFee": 6, "halfHourFee": 14, "fastestFee": 42}
        fw["matrixportal"].network.requests.get.return_value = resp_ok
        fw["mempool_fees"] = None
        fw["last_mempool_fetch"] = None
        fw["update_mempool_fees"](10)
        self.assertEqual(fw["mempool_fees"], (6, 14, 42))
        resp_ok.close.assert_called_once_with()

        # High fee (>=30) uses red accent for FAST tier
        fw["render_network_stats"]("mempool")
        self.assertIn(fw["STATS_RED"], fw["network_stats_bitmap"].pixels.values())

        # Outage preserves cached fees
        fw["matrixportal"].network.requests.get.side_effect = OSError("dns fail")
        fw["update_mempool_fees"](200)
        self.assertEqual(fw["mempool_fees"], (6, 14, 42))

        # Calm fees (<30) use orange for FAST tier
        fw["render_mempool_screen"]((2, 5, 11))
        self.assertIn(fw["STATS_ORANGE"], fw["network_stats_bitmap"].pixels.values())
        self.assertNotIn(fw["STATS_RED"], fw["network_stats_bitmap"].pixels.values())

    def test_difficulty_fetch_parse_outage_and_render(self):
        fw = self.firmware
        resp_ok = Mock(status_code=200)
        resp_ok.json.return_value = {
            "progressPercent": 72.5,
            "difficultyChange": -2.35,
            "remainingBlocks": 554,
            "remainingTime": 332400000,
        }
        fw["matrixportal"].network.requests.get.return_value = resp_ok
        fw["difficulty_data"] = None
        fw["last_difficulty_fetch"] = None
        fw["update_difficulty_adjustment"](10)
        self.assertEqual(fw["difficulty_data"][0], 72.5)
        self.assertAlmostEqual(fw["difficulty_data"][1], -2.35)
        self.assertEqual(fw["difficulty_data"][2], 554)
        self.assertAlmostEqual(fw["difficulty_data"][3], 332400000 / 86400000, places=3)

        # Negative adjustment uses red; positive uses green
        fw["render_network_stats"]("difficulty")
        self.assertIn(fw["STATS_RED"], fw["network_stats_bitmap"].pixels.values())
        fw["render_difficulty_screen"]((95.0, 4.1, 100, 0.5))
        self.assertIn(fw["STATS_GREEN"], fw["network_stats_bitmap"].pixels.values())

        # Outage preserves cached difficulty_data
        cached = fw["difficulty_data"]
        fw["matrixportal"].network.requests.get.side_effect = OSError("timeout")
        fw["update_difficulty_adjustment"](1000)
        self.assertEqual(fw["difficulty_data"], cached)

    def test_night_dimming_schedule_and_palette_updates(self):
        fw = self.firmware
        is_night = fw["_is_night_dim_hour"]
        # Midnight-wrapping window 23..7
        self.assertTrue(is_night(23, 23, 7))
        self.assertTrue(is_night(0, 23, 7))
        self.assertTrue(is_night(6, 23, 7))
        self.assertFalse(is_night(7, 23, 7))
        self.assertFalse(is_night(14, 23, 7))
        # Daytime window 10..15 and empty window
        self.assertTrue(is_night(12, 10, 15))
        self.assertFalse(is_night(15, 10, 15))
        self.assertFalse(is_night(12, 12, 12))

        # Off by default
        self.assertFalse(fw["NIGHT_DIM_ENABLED"])
        self.assertEqual(fw["get_target_dim_level"](local_hour=2), fw["GLOBAL_DIM_LEVEL"])

        # Enable night dimming and enter night hour (02:00)
        fw["NIGHT_DIM_ENABLED"] = True
        fw["get_local_time_struct"].return_value = SimpleNamespace(tm_hour=2, tm_min=0)
        fw["update_night_dimming"](100)
        self.assertEqual(fw["active_dim_level"], fw["NIGHT_DIM_LEVEL"])
        self.assertEqual(fw["matrixportal"].set_text_color.call_count, 6)
        self.assertEqual(
            fw["price_chart_palette"][4],
            fw["dim_color"](0xFFFFFF, fw["NIGHT_DIM_LEVEL"]),
        )
        self.assertEqual(
            fw["network_stats_palette"][fw["STATS_WHITE"]],
            fw["dim_color"](0xFFFFFF, fw["NIGHT_DIM_LEVEL"]),
        )
        self.assertEqual(
            fw["fear_greed_palette"][fw["GAUGE_WHITE_INDEX"]],
            fw["dim_color"](0xFFFFFF, fw["NIGHT_DIM_LEVEL"]),
        )

        # Throttled until NIGHT_DIM_CHECK_INTERVAL unless force=True
        fw["get_local_time_struct"].return_value = SimpleNamespace(tm_hour=9, tm_min=0)
        fw["update_night_dimming"](110)
        self.assertEqual(fw["active_dim_level"], fw["NIGHT_DIM_LEVEL"])
        fw["update_night_dimming"](110, force=True)
        self.assertEqual(fw["active_dim_level"], fw["GLOBAL_DIM_LEVEL"])

    def test_cloud_settings_accepts_night_dim_options(self):
        function = next(
            node for node in TREE.body
            if isinstance(node, ast.FunctionDef) and node.name == "fetch_cloud_settings"
        )
        compiled = compile(ast.Module(body=[function], type_ignores=[]), str(CODE_PATH), "exec")
        namespace = firmware_namespace()
        for statement in function.body:
            if isinstance(statement, ast.Global):
                for name in statement.names:
                    namespace.setdefault(name, 1)
        namespace["api_chart_history_url"] = ""
        response = Mock(status_code=200)
        response.json.return_value = {
            "conf_display_night_dim_enabled": True,
            "conf_display_night_dim_start_hour": 22,
            "conf_display_night_dim_end_hour": 6,
            "conf_display_night_dim_level": 3,
        }
        namespace["settings_url"] = "https://example.test/settings"
        namespace["matrixportal"].network = SimpleNamespace(fetch=Mock(return_value=response))
        exec(compiled, namespace)
        namespace["fetch_cloud_settings"]()
        self.assertTrue(namespace["NIGHT_DIM_ENABLED"])
        self.assertEqual(namespace["NIGHT_DIM_START_HOUR"], 22)
        self.assertEqual(namespace["NIGHT_DIM_END_HOUR"], 6)
        self.assertEqual(namespace["NIGHT_DIM_LEVEL"], 3)

    def test_progress_bar_ticks_default_off_and_opt_in(self):
        fw = self.firmware
        self.assertFalse(fw["STATS_PROGRESS_BAR_TICKS"])
        bmp = fw["network_stats_bitmap"]
        fw["render_difficulty_screen"]((20.0, 2.5, 1600, 11.0))
        # Unfilled interior of bar (x=2..61, y=18..23 -> interior y=19..22, x>=15) has no dim ticks
        interior_ticks = [
            (x, y) for (x, y), c in bmp.pixels.items()
            if 15 <= x <= 60 and 19 <= y <= 22 and c == fw["STATS_DIM"]
        ]
        self.assertEqual(interior_ticks, [])

        fw["STATS_PROGRESS_BAR_TICKS"] = True
        fw["render_difficulty_screen"]((20.0, 2.5, 1600, 11.0))
        interior_ticks = [
            (x, y) for (x, y), c in bmp.pixels.items()
            if 15 <= x <= 60 and 19 <= y <= 22 and c == fw["STATS_DIM"]
        ]
        self.assertGreater(len(interior_ticks), 0)

    def test_stats_dim_stays_visible_on_4bit_matrix_in_night_mode(self):
        fw = self.firmware
        for level in (1, fw["NIGHT_DIM_LEVEL"], 5, 10):
            fw["apply_dim_level"](level)
            dim_rgb = fw["network_stats_palette"][fw["STATS_DIM"]]
            white_rgb = fw["network_stats_palette"][fw["STATS_WHITE"]]
            # bit_depth=4 truncates each 8-bit channel via >> 4; every channel
            # of neutral gray STATS_DIM must remain >= 0x10 to stay lit.
            for shift in (16, 8, 0):
                self.assertGreaterEqual((dim_rgb >> shift) & 0xFF, 0x10)
            if level > 1:
                self.assertLess(dim_rgb, white_rgb)


class BitcoinHistoryTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()
        self.firmware["BLOCK_1M_ENABLED"] = False
        self.firmware["SUPPLY_ENABLED"] = False
        self.firmware["SATS_USD_ENABLED"] = False
        self.firmware["record_chart_price"](65000, 0)
        self.firmware["last_displayed_block_height"] = 940000
        self.firmware["mempool_fees"] = (4, 8, 15)
        self.firmware["difficulty_data"] = (65.0, 2.1, 700, 4.8)

    def test_ordinary_day_skips_bitcoin_history_completely(self):
        fw = self.firmware
        fw["get_local_time_struct"].return_value = SimpleNamespace(
            tm_year=2026, tm_mon=6, tm_mday=15, tm_hour=12, tm_min=0
        )
        self.assertIsNone(fw["get_today_btc_history_event"]())
        # Standard 6-mode cycle (55s dashboard + 125s features = 180s)
        for ts, expected in (
            (0, "dashboard"),
            (54.9, "dashboard"),
            (55, "24h chart"),
            (95, "fear & greed"),
            (115, "halving"),
            (140, "mempool"),
            (160, "difficulty"),
            (180, "dashboard"),
        ):
            fw["update_display_mode"](ts)
            self.assertEqual(fw["display_mode"], expected)

    def test_pizza_day_announces_once_per_cycle_for_15_seconds(self):
        fw = self.firmware
        fw["get_local_time_struct"].return_value = SimpleNamespace(
            tm_year=2026, tm_mon=5, tm_mday=22, tm_hour=12, tm_min=0
        )
        event = fw["get_today_btc_history_event"]()
        self.assertIsNotNone(event)
        self.assertEqual(event[0], "MAY 22")
        self.assertEqual(event[1], "2010")
        self.assertEqual(event[3], "PIZZA DAY")
        self.assertEqual(event[5], "pizza")

        # 40s dashboard + 40s chart + 20s F&G + 25s halving + 20s mempool + 20s diff + 15s history = 180s
        for ts, expected in (
            (0, "dashboard"),
            (39.9, "dashboard"),
            (40, "24h chart"),
            (80, "fear & greed"),
            (100, "halving"),
            (125, "mempool"),
            (145, "difficulty"),
            (165, "btc history"),
            (179.9, "btc history"),
            (180, "dashboard"),
        ):
            fw["update_display_mode"](ts)
            self.assertEqual(fw["display_mode"], expected)

        # Verify pizza sprite rendered with crust, cheese, pepperoni, and basil colors
        fw["render_network_stats"]("btc history")
        icon_colors = {
            c for (x, y), c in fw["network_stats_bitmap"].pixels.items()
            if 2 <= x < 16 and 11 <= y < 26
        }
        self.assertTrue(
            {fw["STATS_ORANGE"], fw["STATS_AMBER"], fw["STATS_RED"], fw["STATS_GREEN"]}.issubset(
                icon_colors
            )
        )

    def test_unsynced_rtc_and_disabled_flag_skip_history(self):
        fw = self.firmware
        # Pre-NTP CircuitPython RTC year 2000 must not falsely trigger an event
        fw["get_local_time_struct"].return_value = SimpleNamespace(
            tm_year=2000, tm_mon=5, tm_mday=22, tm_hour=0, tm_min=0
        )
        self.assertIsNone(fw["get_today_btc_history_event"]())

        # Preview date works regardless of system clock unless disabled
        fw["BTC_HISTORY_PREVIEW_DATE"] = (5, 22)
        self.assertIsNotNone(fw["get_today_btc_history_event"]())
        fw["BTC_HISTORY_ENABLED"] = False
        self.assertIsNone(fw["get_today_btc_history_event"]())

    def test_all_curated_events_and_icons_fit_within_64x32(self):
        fw = self.firmware
        icons = fw["BTC_HISTORY_ICONS"]
        for name, rows in icons.items():
            self.assertEqual(len(rows), 15, f"icon {name} height")
            for row in rows:
                self.assertEqual(len(row), 14, f"icon {name} row width")
        for (month, day), event in fw["BTC_HISTORY_EVENTS"].items():
            self.assertTrue(1 <= month <= 12)
            self.assertTrue(1 <= day <= 31)
            date_label, year_str, l1, l2, detail, icon_name = event
            self.assertIn(icon_name, icons)
            # Check text fits without overflowing the 64px display
            date_w, _ = fw["_measure_bitmap_text"](fw["chart_loading_font"], date_label, tight=True)
            year_w, _ = fw["_measure_bitmap_text"](fw["chart_loading_font"], year_str, tight=True)
            self.assertLessEqual(date_w + year_w + 4, 60, f"header overflow for {event}")
            l2_w, _ = fw["_measure_bitmap_text"](fw["chart_loading_font"], l2, tight=True)
            self.assertLessEqual(l2_w, 43, f"line2 overflow for {event}")
            detail_w, _ = fw["_measure_bitmap_text"](fw["chart_loading_font"], detail, tight=True)
            self.assertLessEqual(detail_w, 43, f"detail overflow for {event}")
            # Render every single event cleanly into the 64x32 bitmap
            fw["render_btc_history_screen"](event)
            self.assertGreater(len(fw["network_stats_bitmap"].pixels), 50)

    def test_dollar_glyphs_in_lean_fonts_and_history_spacing(self):
        fw = self.firmware
        # 4x6-lean.bdf: crisp 3x7 S-with-stems glyph (DWIDTH 4, dy=-1)
        g4 = fw["chart_loading_font"].get_glyph(ord("$"))
        self.assertEqual((g4.width, g4.height, g4.dx, g4.dy, g4.shift_x), (3, 7, 0, -1, 4))
        rows4 = [
            "".join("#" if g4.bitmap[c, r] else "." for c in range(g4.width))
            for r in range(g4.height)
        ]
        self.assertEqual(rows4, [".#.", ".##", "#..", ".#.", "..#", "##.", ".#."])

        # 5x8-lean.bdf: classic 5x7 '$' with top/bottom S hooks and 1px right advance (DWIDTH 6)
        g5 = fw["chart_header_font"].get_glyph(ord("$"))
        self.assertEqual((g5.width, g5.height, g5.dx, g5.dy, g5.shift_x), (5, 7, 0, 0, 6))
        rows5 = [
            "".join("#" if g5.bitmap[c, r] else "." for c in range(g5.width))
            for r in range(g5.height)
        ]
        self.assertEqual(rows5, ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."])

        # Both lean fonts preload '$' in Source/code.py
        preload_lines = {
            line.strip()
            for line in CODE_PATH.read_text().splitlines()
            if ".load_glyphs(" in line
        }
        loading_line = next(l for l in preload_lines if l.startswith("chart_loading_font.load_glyphs("))
        header_line = next(l for l in preload_lines if l.startswith("chart_header_font.load_glyphs("))
        self.assertIn("$", loading_line)
        self.assertIn("$", header_line)

        # Bitcoin History screens with '$' keep 1px dark rows above & below '$' stems with detail at y=25
        for key in ((2, 9), (12, 4)):
            fw["render_btc_history_screen"](fw["BTC_HISTORY_EVENTS"][key])
            pixels = fw["network_stats_bitmap"].pixels
            white_max_y = max(y for (x, y), c in pixels.items() if x >= 20 and c == fw["STATS_WHITE"])
            amber_min_y = min(y for (x, y), c in pixels.items() if x >= 20 and c == fw["STATS_AMBER"])
            amber_max_y = max(y for (x, y), c in pixels.items() if x >= 20 and c == fw["STATS_AMBER"])
            cyan_min_y = min(y for (x, y), c in pixels.items() if x >= 20 and y >= 10 and c == fw["STATS_CYAN"])
            self.assertGreaterEqual(amber_min_y - white_max_y, 2)
            self.assertGreaterEqual(cyan_min_y - amber_max_y, 2)
            self.assertEqual(cyan_min_y, 25)

    def test_cloud_settings_accepts_btc_history_toggle(self):
        function = next(
            node for node in TREE.body
            if isinstance(node, ast.FunctionDef) and node.name == "fetch_cloud_settings"
        )
        compiled = compile(ast.Module(body=[function], type_ignores=[]), str(CODE_PATH), "exec")
        namespace = firmware_namespace()
        for statement in function.body:
            if isinstance(statement, ast.Global):
                for name in statement.names:
                    namespace.setdefault(name, 1)
        namespace["local_chart_history_url"] = ""
        namespace["api_chart_history_url"] = ""
        response = Mock(status_code=200)
        response.json.return_value = {"conf_display_btc_history_enabled": False}
        namespace["settings_url"] = "https://example.test/settings"
        namespace["matrixportal"].network = SimpleNamespace(fetch=Mock(return_value=response))
        exec(compiled, namespace)
        namespace["fetch_cloud_settings"]()
        self.assertFalse(namespace["BTC_HISTORY_ENABLED"])


class FearGreedFeedTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace(mock_fear_greed_fetch=False)

    @staticmethod
    def _mock_response(status_code=200, payload=None):
        resp = Mock(status_code=status_code)
        resp.json.return_value = payload
        return resp

    def test_parse_cmc_prefers_historical_now_and_rounds_floats(self):
        parse = self.firmware["_parse_cmc_fear_greed"]
        payload = {
            "data": {
                "dataList": [{"score": 3, "timestamp": "1796342400"}],
                "historicalValues": {
                    "now": {"score": 2.6, "name": "Extreme fear", "timestamp": "1796436490"}
                },
            }
        }
        self.assertEqual(parse(payload), 3)

    def test_parse_cmc_falls_back_to_latest_datalist_entry(self):
        parse = self.firmware["_parse_cmc_fear_greed"]
        payload = {
            "data": {
                "dataList": [
                    {"score": 14, "timestamp": "1796342400"},
                    {"score": 21, "timestamp": "1796436490"},
                ]
            }
        }
        self.assertEqual(parse(payload), 21)

    def test_parsers_reject_out_of_range_and_malformed_payloads(self):
        parse_cmc = self.firmware["_parse_cmc_fear_greed"]
        parse_alt = self.firmware["_parse_alternative_fear_greed"]
        self.assertIsNone(parse_cmc({"data": {"historicalValues": {"now": {"score": 105}}}}))
        self.assertIsNone(parse_cmc({"data": {}}))
        self.assertIsNone(parse_cmc(None))
        self.assertIsNone(parse_alt({"data": [{"value": "-1"}]}))
        self.assertIsNone(parse_alt({"data": [{"value": "abc"}]}))
        self.assertIsNone(parse_alt({}))

    def test_fetch_order_defaults_to_cmc_then_alternative(self):
        fw = self.firmware
        self.assertEqual(fw["_fear_greed_fetch_order"](), ("cmc", "alternative"))
        fw["FEAR_GREED_SOURCE"] = "alternative"
        self.assertEqual(fw["_fear_greed_fetch_order"](), ("alternative", "cmc"))
        fw["FEAR_GREED_FALLBACK_ENABLED"] = False
        self.assertEqual(fw["_fear_greed_fetch_order"](), ("alternative",))
        fw["FEAR_GREED_SOURCE"] = "cmc"
        self.assertEqual(fw["_fear_greed_fetch_order"](), ("cmc",))

    def test_primary_cmc_succeeds_without_calling_fallback(self):
        fw = self.firmware
        cmc_resp = self._mock_response(
            200,
            {"data": {"historicalValues": {"now": {"score": 2}}}},
        )
        fw["matrixportal"].network.requests.get.return_value = cmc_resp
        self.assertEqual(fw["fetch_fear_greed_index"](), 2)
        fw["matrixportal"].network.requests.get.assert_called_once_with(
            "https://api.coinmarketcap.com/data-api/v3/fear-greed/chart"
            "?start=1796264200&end=1796437000",
            timeout=10,
        )
        cmc_resp.close.assert_called_once()

    def test_cmc_failure_falls_back_to_alternative_me(self):
        fw = self.firmware
        cmc_resp = self._mock_response(403, {})
        alt_resp = self._mock_response(200, {"data": [{"value": "9"}]})
        fw["matrixportal"].network.requests.get.side_effect = [cmc_resp, alt_resp]
        self.assertEqual(fw["fetch_fear_greed_index"](), 9)
        self.assertEqual(fw["matrixportal"].network.requests.get.call_count, 2)
        cmc_resp.close.assert_called_once()
        alt_resp.close.assert_called_once()

    def test_unsynced_clock_skips_cmc_and_uses_alternative_fallback(self):
        fw = self.firmware
        fw["time"] = SimpleNamespace(monotonic=lambda: 0, time=lambda: 946684800)
        alt_resp = self._mock_response(200, {"data": [{"value": "12"}]})
        fw["matrixportal"].network.requests.get.return_value = alt_resp
        self.assertEqual(fw["fetch_fear_greed_index"](), 12)
        fw["matrixportal"].network.requests.get.assert_called_once_with(
            fw["FEAR_GREED_API_URL"], timeout=10
        )

    def test_alternative_primary_falls_back_to_cmc_on_network_error(self):
        fw = self.firmware
        fw["FEAR_GREED_SOURCE"] = "alternative"
        cmc_resp = self._mock_response(
            200,
            {"data": {"historicalValues": {"now": {"score": 44}}}},
        )
        fw["matrixportal"].network.requests.get.side_effect = [OSError("timeout"), cmc_resp]
        self.assertEqual(fw["fetch_fear_greed_index"](), 44)
        self.assertEqual(fw["matrixportal"].network.requests.get.call_count, 2)
        cmc_resp.close.assert_called_once()

    def test_fallback_disabled_stops_after_primary_failure(self):
        fw = self.firmware
        fw["FEAR_GREED_FALLBACK_ENABLED"] = False
        cmc_resp = self._mock_response(500, {})
        fw["matrixportal"].network.requests.get.return_value = cmc_resp
        self.assertIsNone(fw["fetch_fear_greed_index"]())
        self.assertEqual(fw["matrixportal"].network.requests.get.call_count, 1)
        cmc_resp.close.assert_called_once()


class NetworkModesTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()

    @staticmethod
    def _mock_response(status_code=200, payload=None):
        resp = Mock(status_code=status_code)
        resp.json.return_value = payload
        return resp

    def test_block_1m_countdown_celebration_and_auto_retire(self):
        fw = self.firmware
        self.assertEqual(fw["_block_1m_state"](978823)[0], "countdown")
        self.assertEqual(fw["_block_1m_state"](978823)[1], 21177)
        fw["render_block_1m_screen"](978823)
        self.assertTrue(fw["network_stats_bitmap"].pixels)

        # Milestone celebration active from 1,000,000 through 1,000,999
        self.assertEqual(fw["_block_1m_state"](1000000)[0], "celebrate")
        fw["render_block_1m_screen"](1000000)
        pixels = fw["network_stats_bitmap"].pixels
        self.assertTrue(pixels)
        # Orange top and bottom accent bars at y=0 and y=31
        self.assertEqual(pixels[(2, 0)], fw["STATS_ORANGE"])
        self.assertEqual(pixels[(61, 31)], fw["STATS_ORANGE"])

        # Auto-retires cleanly once 1,001,000 is reached
        self.assertIsNone(fw["_block_1m_state"](1001000))

    def test_hashrate_parse_fetch_and_render_eh_and_zh(self):
        fw = self.firmware
        payload = {
            "currentHashrate": 980.5e18,
            "currentDifficulty": 145.1e12,
            "hashrates": [
                {"avgHashrate": 920e18},
                {"avgHashrate": 960e18},
                {"avgHashrate": 1050e18},
                {"avgHashrate": 980.5e18},
            ],
        }
        resp = self._mock_response(200, payload)
        fw["matrixportal"].network.requests.get.return_value = resp
        fw["update_hashrate_stats"](10)
        self.assertEqual(fw["hashrate_data"][0], 980.5)
        self.assertEqual(fw["hashrate_data"][1], 145.1)
        self.assertEqual(len(fw["hashrate_data"][2]), 4)
        resp.close.assert_called_once()

        # Render EH/S, ZH/S, and single-point fallback cleanly inside 64x32 bounds
        fw["render_hashrate_screen"](fw["hashrate_data"])
        pixels = fw["network_stats_bitmap"].pixels
        self.assertTrue(pixels)
        # No gray baseline bar at y=30
        self.assertNotIn(fw["STATS_DIM"], pixels.values())
        fw["render_hashrate_screen"]((1056.0, 150.0, (980.0, 1020.0, 1056.0)))
        self.assertTrue(fw["network_stats_bitmap"].pixels)
        fw["render_hashrate_screen"]((980.0, 145.0, (980.0,)))
        self.assertEqual(fw["network_stats_bitmap"].pixels[(61, 24)], fw["STATS_WHITE"])

    def test_plus_symbol_is_square_in_hashrate_and_small_font(self):
        fw = self.firmware
        bm = fw["network_stats_bitmap"]
        # Positive 30d delta (+8%) in Hashrate uses 4x6-lean.bdf at top=10
        fw["render_hashrate_screen"]((850.0, 112.0, (800.0, 820.0, 840.0, 864.0)))
        delta_w, _ = fw["_measure_bitmap_text"](fw["chart_loading_font"], "+8%", tight=True)
        plus_x = 62 - delta_w
        plus_coords = {
            (x - plus_x, y - 10)
            for (x, y), color in bm.pixels.items()
            if plus_x <= x < plus_x + 3 and 10 <= y <= 14 and color == fw["STATS_GREEN"]
        }
        # Expect a 3x3 square centered at y=12 (rows 1..3), not the tall 3x5 glyph (rows 0..4)
        self.assertEqual(
            plus_coords,
            {(1, 1), (0, 2), (1, 2), (2, 2), (1, 3)},
        )
        # Standalone '+' in 4x6-lean.bdf also renders as a 3x3 square centered with '-'
        bm.fill(0)
        fw["_draw_bitmap_text"](bm, fw["chart_loading_font"], "+-", 4, 10, fw["STATS_GREEN"], tight=True)
        plus_only = {(x - 4, y - 10) for (x, y) in bm.pixels if 4 <= x < 7}
        minus_rows = {y - 10 for (x, y) in bm.pixels if 8 <= x < 11}
        self.assertEqual(plus_only, {(1, 1), (0, 2), (1, 2), (2, 2), (1, 3)})
        self.assertEqual(minus_rows, {2})

    def test_lightning_parse_fetch_and_render(self):
        fw = self.firmware
        payload = {
            "latest": {
                "total_capacity": 375379668018,
                "node_count": 16230,
                "channel_count": 32518,
            }
        }
        resp = self._mock_response(200, payload)
        fw["matrixportal"].network.requests.get.return_value = resp
        fw["update_lightning_stats"](10)
        self.assertEqual(fw["lightning_data"], (3754, 16230, 32518))
        resp.close.assert_called_once()

        fw["render_lightning_screen"](fw["lightning_data"])
        pixels = fw["network_stats_bitmap"].pixels
        self.assertTrue(pixels)
        # No gray divider line under LIGHTNING header
        self.assertNotIn(fw["STATS_DIM"], pixels.values())
        # Capacity occupies y=9..14, 3px gap at y=15..17, NODES at y=18..22, 2px gap at y=23..24, CHANS at y=25..29
        cap_rows = {y for (x, y), c in pixels.items() if x >= 19 and c == fw["STATS_WHITE"]}
        nodes_rows = {y for (x, y), c in pixels.items() if x >= 19 and c == fw["STATS_CYAN"]}
        chans_rows = {y for (x, y), c in pixels.items() if x >= 19 and c == fw["STATS_GREEN"]}
        self.assertEqual((min(cap_rows), max(cap_rows)), (9, 14))
        self.assertEqual((min(nodes_rows), max(nodes_rows)), (18, 22))
        self.assertEqual((min(chans_rows), max(chans_rows)), (25, 29))
        self.assertEqual(fw["_format_compact_count"](16230), "16.2K")
        self.assertEqual(fw["_format_compact_count"](950), "950")

    def test_rotation_includes_block_1m_hashrate_and_lightning(self):
        fw = self.firmware
        fw["conf_display_chart_enabled"] = False
        fw["FEAR_GREED_ENABLED"] = False
        fw["HALVING_ENABLED"] = False
        fw["MEMPOOL_ENABLED"] = False
        fw["DIFFICULTY_ENABLED"] = False
        fw["BTC_HISTORY_ENABLED"] = False
        fw["SUPPLY_ENABLED"] = False
        fw["SATS_USD_ENABLED"] = False
        fw["last_displayed_block_height"] = 978823
        fw["hashrate_data"] = (980.5, 145.1, (950.0, 980.5))
        fw["lightning_data"] = (3754, 16230, 32518)
        # 36s features (12 + 12 + 12) -> 144s dashboard
        for ts, expected in (
            (0, "dashboard"),
            (143.9, "dashboard"),
            (144, "block 1m"),
            (156, "hashrate"),
            (168, "lightning"),
            (180, "dashboard"),
        ):
            fw["update_display_mode"](ts)
            self.assertEqual(fw["display_mode"], expected, f"at t={ts}")


class AllTimeHighTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()

    @staticmethod
    def _mock_response(status_code=200, payload=None):
        resp = Mock(status_code=status_code)
        resp.json.return_value = payload
        return resp

    def test_ath_fetch_falls_back_from_coingecko_to_coinpaprika(self):
        fw = self.firmware
        cg_fail = self._mock_response(429, {})
        cp_ok = self._mock_response(200, {"quotes": {"USD": {"ath_price": 131500.4}}})
        fw["matrixportal"].network.requests.get.side_effect = [cg_fail, cp_ok]
        fw["update_btc_ath"](10)
        self.assertEqual(fw["btc_ath_usd"], 131500)
        cg_fail.close.assert_called_once()
        cp_ok.close.assert_called_once()

    def test_ath_price_formatting_across_6_7_and_8_figures(self):
        fw = self.firmware
        # 6 figures: airy Arial-Bold-12, no dollar sign, no commas
        text6, font6, tight6 = fw["_format_ath_price"](127450)
        self.assertEqual(text6, "127450")
        self.assertIs(font6, fw["big_number_font"])
        self.assertFalse(tight6)

        # 7 figures: tight Arial-Bold-12, still fits in 64px without commas
        text7, font7, tight7 = fw["_format_ath_price"](1250000)
        self.assertEqual(text7, "1250000")
        self.assertIs(font7, fw["big_number_font"])
        self.assertTrue(tight7)

        # 8 figures: compact M notation in Arial-Bold-12
        text8, font8, _ = fw["_format_ath_price"](12500000)
        self.assertEqual(text8, "12.50M")
        self.assertIs(font8, fw["big_number_font"])

        for sample in (127450, 1250000, 12500000):
            fw["render_ath_screen"](sample)
            self.assertTrue(fw["network_stats_bitmap"].pixels)

    def test_ath_trigger_interrupt_and_anti_spam_hysteresis(self):
        fw = self.firmware
        fw["btc_ath_usd"] = 126080
        fw["record_chart_price"](126000, 0)

        # Price below ATH does not trigger
        fw["record_btc_ath_price"](126000, 10)
        self.assertIsNone(fw["_active_ath_price"](10))
        self.assertFalse(fw["ath_pending_interrupt"])

        # First breakout immediately triggers interrupt
        fw["record_btc_ath_price"](127000, 20)
        self.assertEqual(fw["_active_ath_price"](20), 127000)
        self.assertTrue(fw["ath_pending_interrupt"])
        fw["time"].monotonic = lambda: 20
        fw["update_display_mode"](20)
        self.assertEqual(fw["display_mode"], "all time high")
        self.assertFalse(fw["ath_pending_interrupt"])

        # Tiny tick (+$100, < 0.5%) inside cooldown updates displayed record without re-interrupting
        fw["record_btc_ath_price"](127100, 50)
        self.assertEqual(fw["_active_ath_price"](50), 127100)
        self.assertFalse(fw["ath_pending_interrupt"])

        # Meaningful jump (>= +0.5% above last interrupt 127000 -> >= 127635) re-interrupts immediately
        fw["record_btc_ath_price"](128000, 60)
        self.assertTrue(fw["ath_pending_interrupt"])

        # Preview override works independently of live price
        fw["ath_celebration_price"] = None
        fw["ATH_PREVIEW_PRICE"] = 135000
        self.assertEqual(fw["_active_ath_price"](100), 135000)


class TickerScreenSyncTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()

    def test_reconciles_all_known_segments_with_live_screen_data(self):
        fw = self.firmware
        raw = (
            "24h Chg: 1% | ATH: 126080  (-26%) | Hash: 21 EH/s | "
            "Diff: 145T | Diff Adj: -6.47% in 597 blocks | "
            "Fast Fee: 6 sats/vB | FGI: 6 (Extreme Fear)"
        )
        fw["fear_greed_value"] = 3
        fw["mempool_fees"] = (7, 5, 4)
        fw["difficulty_data"] = (70.4, -6.48, 597, 4.4)
        fw["hashrate_data"] = (984.7, 145.09, (956.0, 984.7))
        fw["btc_ath_usd"] = 126080
        fw["last_displayed_btc_price"] = "48068"
        # Populate 48 half-hour buckets representing +3.7% 24h move
        for idx in range(48):
            price = 46350 if idx == 0 else (48068 if idx == 47 else 47200)
            fw["record_chart_price"](price, idx * 1800)

        reconciled = fw["reconcile_ticker_message"](raw)
        self.assertEqual(
            reconciled,
            "24h Chg: +3.7% | ATH: 126080 (-62%) | Hash: 985 EH/s | "
            "Diff: 145T | Diff Adj: -6.5% in 597 blocks | "
            "Fast Fee: 7 sats/vB | FGI: 3 (Extreme Fear)",
        )

    def test_preserves_server_values_when_screen_data_missing_or_partial_chart(self):
        fw = self.firmware
        raw = (
            "24h Chg: 1% | ATH: 126080  (-26%) | Hash: 21 EH/s | "
            "Custom Note | FGI: 6 (Extreme Fear)"
        )
        # Only 5 chart buckets (< 40 minimum): should keep server 24h Chg intact
        for idx in range(5):
            fw["record_chart_price"](50000 + idx * 100, idx * 1800)
        fw["fear_greed_value"] = 78
        fw["hashrate_data"] = (1056.0, 150.2, (1000.0, 1056.0))
        fw["mempool_fees"] = (1, 1, 1)

        reconciled = fw["reconcile_ticker_message"](raw)
        self.assertEqual(
            reconciled,
            "24h Chg: 1% | ATH: 126080  (-26%) | Hash: 1.06 ZH/s | "
            "Custom Note | FGI: 78 (Extreme Greed)",
        )

        # Singular sat/vB and NEW ATH! formatting
        fw["btc_ath_usd"] = 126080
        fw["last_displayed_btc_price"] = "128500"
        self.assertEqual(
            fw["reconcile_ticker_message"]("ATH: 126080 (-1%) | Fast Fee: 9 sats/vB"),
            "ATH: 128500 (NEW ATH!) | Fast Fee: 1 sat/vB",
        )

    def test_opt_out_flag_and_non_piped_custom_ticker(self):
        fw = self.firmware
        raw = "Hash: 21 EH/s | FGI: 6 (Extreme Fear)"
        fw["fear_greed_value"] = 3
        fw["hashrate_data"] = (985.0, 145.0, (985.0,))
        fw["TICKER_SYNC_WITH_SCREENS"] = False
        self.assertEqual(fw["reconcile_ticker_message"](raw), raw)

        fw["TICKER_SYNC_WITH_SCREENS"] = True
        self.assertEqual(
            fw["reconcile_ticker_message"]("Happy Bitcoin Pizza Day!"),
            "Happy Bitcoin Pizza Day!",
        )


class MacroSoundMoneyTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()

    @staticmethod
    def _mock_response(status_code=200, payload=None):
        resp = Mock(status_code=status_code)
        resp.json.return_value = payload
        return resp

    def test_us_debt_parse_leap_date_fetch_and_render(self):
        fw = self.firmware
        self.assertEqual(fw["_shift_iso_date_years"]("2024-02-29", 1), "2023-02-28")
        self.assertEqual(fw["_shift_iso_date_years"]("2024-02-29", 4), "2020-02-29")
        self.assertEqual(fw["_format_debt_trillions"](40.81e12, detailed=True), "$40.81T")
        self.assertEqual(fw["_format_debt_trillions"](38.4e12, detailed=False), "$38T")
        self.assertEqual(fw["_format_compact_pct"](6.34), "+6.3%")
        self.assertEqual(fw["_format_compact_pct"](41.2), "+41%")
        self.assertEqual(fw["_format_compact_pct"](-10.4), "-10%")

        r_latest = self._mock_response(
            200,
            {"data": [{"record_date": "2026-12-04", "tot_pub_debt_out_amt": "40810000000000.00"}]},
        )
        r_1y = self._mock_response(
            200,
            {"data": [{"record_date": "2025-12-04", "tot_pub_debt_out_amt": "38400000000000.00"}]},
        )
        r_5y = self._mock_response(
            200,
            {"data": [{"record_date": "2021-12-03", "tot_pub_debt_out_amt": "28950000000000.00"}]},
        )
        fw["matrixportal"].network.requests.get.side_effect = [r_latest, r_1y, r_5y]
        fw["update_us_debt_stats"](10)
        self.assertEqual(fw["us_debt_data"], (40.81e12, 38.4e12, 28.95e12))
        for resp in (r_latest, r_1y, r_5y):
            resp.close.assert_called_once()

        fw["render_network_stats"]("us debt")
        pixels = fw["network_stats_bitmap"].pixels
        self.assertTrue(pixels)
        # US flag icon (blue canton + red/white stripes), white header & rows, red hero & +pct deltas
        self.assertIn(fw["STATS_BLUE"], pixels.values())
        self.assertIn(fw["STATS_WHITE"], pixels.values())
        self.assertIn(fw["STATS_RED"], pixels.values())
        self.assertEqual(pixels.get((2, 1)), fw["STATS_BLUE"])
        self.assertEqual(pixels.get((3, 2)), fw["STATS_WHITE"])
        self.assertEqual(pixels.get((6, 1)), fw["STATS_RED"])
        hero_colors = {c for (x, y), c in pixels.items() if 9 <= y <= 15}
        self.assertEqual(hero_colors, {fw["STATS_RED"]})
        self.assertNotIn(fw["STATS_ORANGE"], pixels.values())

        # Partial data (missing 5Y) still renders cleanly
        fw["render_us_debt_screen"]((40.81e12, 38.4e12, None))
        self.assertTrue(fw["network_stats_bitmap"].pixels)

    def test_gold_yahoo_parse_fallbacks_and_btc_gold_render(self):
        fw = self.firmware
        now_unix = int(std_time.mktime((2026, 12, 7, 12, 0, 0, 0, 0, -1)))
        year_sec = 365.25 * 86400
        timestamps = [
            int(now_unix - 4 * year_sec),
            int(now_unix - 3 * year_sec),
            int(now_unix - 2 * year_sec),
            int(now_unix - 1 * year_sec),
            now_unix,
        ]
        closes = [1795.0, 2045.0, 2635.0, 3120.0, 3739.0]
        yahoo_payload = {
            "chart": {
                "result": [
                    {
                        "meta": {"regularMarketPrice": 3739.25},
                        "timestamp": timestamps,
                        "indicators": {"quote": [{"close": closes}]},
                    }
                ]
            }
        }
        parsed = fw["_parse_gold_yahoo"](yahoo_payload, now_unix=now_unix)
        self.assertIsNotNone(parsed)
        spot, hist = parsed
        self.assertAlmostEqual(spot, 3739.25, places=2)
        self.assertEqual(hist, {1: 3120.0, 2: 2635.0, 3: 2045.0, 4: 1795.0})

        # Fallback from Yahoo -> CoinGecko -> CoinPaprika
        y_fail = self._mock_response(503, {})
        cg_fail = self._mock_response(429, {})
        cp_ok = self._mock_response(200, {"quotes": {"USD": {"price": 3741.5}}})
        fw["matrixportal"].network.requests.get.side_effect = [y_fail, cg_fail, cp_ok]
        fw["update_gold_stats"](10)
        self.assertEqual(fw["gold_data"], (3741.5, {}))
        for resp in (y_fail, cg_fail, cp_ok):
            resp.close.assert_called_once()
        self.assertGreaterEqual(fw["gc"].collect.call_count, 3)

        # Render BTC vs Gold ratio + flippening progress bar
        fw["last_displayed_btc_price"] = "47885"
        fw["last_displayed_block_height"] = 978823
        fw["render_network_stats"]("btc gold")
        pixels = fw["network_stats_bitmap"].pixels
        self.assertTrue(pixels)
        self.assertIn(fw["STATS_AMBER"], pixels.values())
        self.assertIn(fw["STATS_ORANGE"], pixels.values())
        self.assertIn(fw["STATS_WHITE"], pixels.values())

    def test_btc_price_history_fetch_leap_day_and_table_render(self):
        fw = self.firmware
        # Unsynced RTC (year 2000) returns None cleanly
        fw["get_local_time_struct"].return_value = SimpleNamespace(
            tm_year=2000, tm_mon=2, tm_mday=29, tm_hour=12, tm_min=0
        )
        self.assertIsNone(fw["fetch_btc_historical_prices"]())

        # Leap day clamps to Feb 28 for non-leap years and keeps Feb 29 for leap year 4Y ago
        fw["get_local_time_struct"].return_value = SimpleNamespace(
            tm_year=2028, tm_mon=2, tm_mday=29, tm_hour=12, tm_min=0
        )
        resps = [
            self._mock_response(200, {"prices": [{"USD": 89200}]}),
            self._mock_response(200, {"prices": [{"USD": 100400}]}),
            self._mock_response(200, {"prices": [{"USD": 43800}]}),
            self._mock_response(200, {"prices": [{"USD": 17100}]}),
        ]
        fw["matrixportal"].network.requests.get.side_effect = resps
        fw["update_btc_historical_prices"](10)
        self.assertEqual(
            fw["btc_historical_prices"],
            {
                1: (89200.0, "FEB 2027"),
                2: (100400.0, "FEB 2026"),
                3: (43800.0, "FEB 2025"),
                4: (17100.0, "FEB 2024"),
            },
        )
        for resp in resps:
            resp.close.assert_called_once()

        # Price formatter across scales
        self.assertEqual(fw["_format_table_price"](1250000, with_dollar=True), "$1.2M")
        self.assertEqual(fw["_format_table_price"](100400), "100K")
        self.assertEqual(fw["_format_table_price"](89200), "89K")
        self.assertEqual(fw["_format_table_price"](950, with_dollar=True), "$950")

        fw["last_displayed_btc_price"] = "47885"
        fw["render_network_stats"]("btc history table")
        pixels = fw["network_stats_bitmap"].pixels
        self.assertTrue(pixels)
        # Mix of red (1Y/2Y losses) and green (3Y/4Y gains), orange header, white prices
        self.assertIn(fw["STATS_RED"], pixels.values())
        self.assertIn(fw["STATS_GREEN"], pixels.values())
        self.assertIn(fw["STATS_ORANGE"], pixels.values())
        self.assertIn(fw["STATS_WHITE"], pixels.values())

    def test_btc_gold_history_cycling_and_opt2_btc_icon(self):
        fw = self.firmware
        fw["last_displayed_btc_price"] = "47885"
        fw["btc_historical_prices"] = {
            1: (89200.0, "DEC 2025"),
            2: (100400.0, "DEC 2024"),
            3: (43800.0, "DEC 2023"),
            4: (17100.0, "DEC 2022"),
        }
        fw["gold_data"] = (
            3739.0,
            {1: 3120.0, 2: 2635.0, 3: 2045.0, 4: 1795.0},
        )
        # Order starts with 4Y AGO, then 1Y, 2Y, 3Y
        self.assertEqual(
            fw["_available_btc_gold_history_years"](
                fw["btc_historical_prices"], fw["gold_data"]
            ),
            (4, 1, 2, 3),
        )

        # Render 4Y AGO (BTC outperforms gold -> green footer) and 1Y AGO (gold outperforms -> amber footer)
        for yrs in (4, 1, 2, 3):
            fw["render_btc_gold_history_screen"](
                47885.0, fw["btc_historical_prices"], fw["gold_data"], yrs
            )
            pixels = fw["network_stats_bitmap"].pixels
            self.assertTrue(pixels)
            # Standalone classic serif orange ₿ icon (flush middle) at (2, 9)..(8, 15)
            coin_colors = {
                c for (x, y), c in pixels.items() if 2 <= x <= 8 and 9 <= y <= 15
            }
            self.assertEqual(coin_colors, {fw["STATS_ORANGE"]})
            # Double vertical stems, top/bottom left serifs, flush middle, open bowls
            self.assertEqual(pixels.get((4, 9)), fw["STATS_ORANGE"])
            self.assertEqual(pixels.get((6, 9)), fw["STATS_ORANGE"])
            self.assertEqual(pixels.get((3, 10)), fw["STATS_ORANGE"])
            self.assertEqual(pixels.get((3, 14)), fw["STATS_ORANGE"])
            self.assertNotIn((3, 12), pixels)
            self.assertNotIn((5, 11), pixels)
            self.assertNotIn((5, 13), pixels)
            # 7x6 gold bars icon at (2, 18)..(8, 22)
            gold_colors = {
                c for (x, y), c in pixels.items() if 2 <= x <= 8 and 18 <= y <= 22
            }
            self.assertIn(fw["STATS_AMBER"], gold_colors)

    def test_supply_scarcity_math_and_render(self):
        fw = self.firmware
        # Epoch 0: block 100 (blocks 0..100 inclusive) -> 5050 BTC mined, 50 BTC subsidy
        mined0, left0, pct0, sub0 = fw["_supply_stats"](100)
        self.assertAlmostEqual(mined0, 5050.0)
        self.assertAlmostEqual(sub0, 50.0)
        self.assertAlmostEqual(left0, 21000000.0 - 5050.0)

        # Epoch 4 (current, block 940000): 19.98M+ BTC mined, 3.125 subsidy, ~95.2% progress fraction
        mined4, left4, pct4, sub4 = fw["_supply_stats"](940000)
        self.assertGreater(mined4, 19900000.0)
        self.assertLess(mined4, 21000000.0)
        self.assertAlmostEqual(sub4, 3.125)
        self.assertGreater(pct4, 0.94)
        self.assertLess(pct4, 1.0)

        fw["last_displayed_block_height"] = 940000
        fw["render_network_stats"]("supply")
        pixels = fw["network_stats_bitmap"].pixels
        self.assertTrue(pixels)
        self.assertIn(fw["STATS_ORANGE"], pixels.values())
        self.assertIn(fw["STATS_WHITE"], pixels.values())
        self.assertIn(fw["STATS_CYAN"], pixels.values())

    def test_sats_per_dollar_render_with_and_without_history(self):
        fw = self.firmware
        fw["last_displayed_btc_price"] = "47885"
        fw["btc_historical_prices"] = None
        fw["render_network_stats"]("sats usd")
        self.assertTrue(fw["network_stats_bitmap"].pixels)

        # With 1Y and 4Y historical BTC prices
        fw["btc_historical_prices"] = {
            1: (89200.0, "DEC 2025"),
            4: (17100.0, "DEC 2022"),
        }
        fw["render_network_stats"]("sats usd")
        pixels = fw["network_stats_bitmap"].pixels
        self.assertIn(fw["STATS_WHITE"], pixels.values())
        self.assertIn(fw["STATS_ORANGE"], pixels.values())
        self.assertIn(fw["STATS_GREEN"], pixels.values())
        self.assertIn(fw["STATS_RED"], pixels.values())

        # Extreme hyperbitcoinization (> $1M BTC -> < 100 sats/$1) renders cleanly
        fw["render_sats_usd_screen"](1250000.0, fw["btc_historical_prices"])
        self.assertTrue(fw["network_stats_bitmap"].pixels)

    def test_thematic_four_chapter_rotation_order_floor_and_card_cycling(self):
        fw = self.firmware
        # Populate every screen so all 14 screens are active in one cycle
        fw["record_chart_price"](47885, 0)
        fw["last_displayed_btc_price"] = "47885"
        fw["last_displayed_block_height"] = 940000
        fw["fear_greed_value"] = 25
        fw["mempool_fees"] = (4, 8, 15)
        fw["difficulty_data"] = (65.0, 2.1, 700, 4.8)
        fw["hashrate_data"] = (980.5, 145.1, (950.0, 980.5))
        fw["lightning_data"] = (3754, 16230, 32518)
        fw["us_debt_data"] = (40.81e12, 38.4e12, 28.95e12)
        fw["gold_data"] = (
            3739.0,
            {1: 3120.0, 2: 2635.0, 3: 2045.0, 4: 1795.0},
        )
        fw["btc_historical_prices"] = {
            1: (89200.0, "DEC 2025"),
            2: (100400.0, "DEC 2024"),
            3: (43800.0, "DEC 2023"),
            4: (17100.0, "DEC 2022"),
        }
        # Pizza Day so Milestone chapter also triggers
        fw["get_local_time_struct"].return_value = SimpleNamespace(
            tm_year=2026, tm_mon=5, tm_mday=22, tm_hour=12, tm_min=0
        )

        expected_sequence = [
            ("dashboard", fw["DASHBOARD_MIN_SHOW_FOR"]),
            # Chapter 1: Market & Price
            ("24h chart", fw["conf_display_chart_duration"]),
            ("fear & greed", fw["FEAR_GREED_SHOW_FOR"]),
            ("btc history table", fw["BTC_PRICE_HISTORY_SHOW_FOR"]),
            ("sats usd", fw["SATS_USD_SHOW_FOR"]),
            # Chapter 2: Sound Money & Macro
            ("btc gold", fw["BTC_GOLD_SHOW_FOR"]),
            ("btc gold history", fw["BTC_GOLD_HISTORY_SHOW_FOR"]),
            ("us debt", fw["US_DEBT_SHOW_FOR"]),
            ("supply", fw["SUPPLY_SHOW_FOR"]),
            # Chapter 3: Network & Protocol
            ("halving", fw["HALVING_SHOW_FOR"]),
            ("block 1m", fw["BLOCK_1M_SHOW_FOR"]),
            ("mempool", fw["MEMPOOL_SHOW_FOR"]),
            ("difficulty", fw["DIFFICULTY_SHOW_FOR"]),
            ("hashrate", fw["HASHRATE_SHOW_FOR"]),
            ("lightning", fw["LIGHTNING_SHOW_FOR"]),
            # Chapter 4: Milestones
            ("btc history", fw["BTC_HISTORY_SHOW_FOR"]),
        ]

        t = 0.0
        for mode, duration in expected_sequence:
            fw["update_display_mode"](t)
            self.assertEqual(fw["display_mode"], mode, f"expected {mode} at t={t}")
            t += duration

        # Back to dashboard on next cycle, and btc_gold_history_cycle_idx incremented by 1
        fw["update_display_mode"](t)
        self.assertEqual(fw["display_mode"], "dashboard")
        self.assertEqual(fw["btc_gold_history_cycle_idx"], 1)

        # Advance 3 more full cycles to confirm btc_gold_history cycles 4Y -> 1Y -> 2Y -> 3Y -> 4Y
        cycle_len = sum(d for _, d in expected_sequence)
        for cycle in range(1, 5):
            # Step through each mode in this cycle
            ct = cycle * cycle_len
            for _, duration in expected_sequence:
                fw["update_display_mode"](ct)
                ct += duration
        self.assertEqual(fw["btc_gold_history_cycle_idx"] % 4, 1)

    def test_cloud_settings_accepts_all_six_macro_screen_toggles(self):
        function = next(
            node for node in TREE.body
            if isinstance(node, ast.FunctionDef) and node.name == "fetch_cloud_settings"
        )
        compiled = compile(ast.Module(body=[function], type_ignores=[]), str(CODE_PATH), "exec")
        namespace = firmware_namespace()
        for statement in function.body:
            if isinstance(statement, ast.Global):
                for name in statement.names:
                    namespace.setdefault(name, 1)
        namespace["local_chart_history_url"] = ""
        namespace["api_chart_history_url"] = ""
        response = Mock(status_code=200)
        response.json.return_value = {
            "conf_display_us_debt_enabled": False,
            "conf_display_btc_gold_enabled": False,
            "conf_display_btc_price_history_enabled": False,
            "conf_display_btc_gold_history_enabled": False,
            "conf_display_supply_enabled": False,
            "conf_display_sats_usd_enabled": False,
        }
        namespace["settings_url"] = "https://example.test/settings"
        namespace["matrixportal"].network = SimpleNamespace(fetch=Mock(return_value=response))
        exec(compiled, namespace)
        namespace["fetch_cloud_settings"]()
        self.assertFalse(namespace["US_DEBT_ENABLED"])
        self.assertFalse(namespace["BTC_GOLD_ENABLED"])
        self.assertFalse(namespace["BTC_PRICE_HISTORY_ENABLED"])
        self.assertFalse(namespace["BTC_GOLD_HISTORY_ENABLED"])
        self.assertFalse(namespace["SUPPLY_ENABLED"])
        self.assertFalse(namespace["SATS_USD_ENABLED"])

    def test_dashboard_holds_after_blocking_ticker_scroll_and_allows_interrupts(self):
        fw = self.firmware
        fw["record_chart_price"](47885, 0)
        fw["last_displayed_btc_price"] = "47885"
        fw["last_displayed_block_height"] = 940000
        fw["fear_greed_value"] = 25
        fw["mempool_fees"] = (4, 8, 15)
        fw["difficulty_data"] = (65.0, 2.1, 700, 4.8)
        fw["hashrate_data"] = (980.5, 145.1, (950.0, 980.5))
        fw["lightning_data"] = (3754, 16230, 32518)
        fw["us_debt_data"] = (40.81e12, 38.4e12, 28.95e12)

        # Dashboard started at t=0; blocking ticker scroll finishes at t=42s
        # (past DASHBOARD_MIN_SHOW_FOR=40s). Must hold for a full 30s post-scroll!
        fw["display_mode"] = "dashboard"
        fw["display_mode_started"] = 0
        fw["last_ticker_finished"] = 42
        hold = fw["DASHBOARD_POST_TICKER_HOLD"]
        self.assertEqual(hold, 30)

        fw["update_display_mode"](42.1)
        self.assertEqual(fw["display_mode"], "dashboard")
        fw["update_display_mode"](42 + hold - 0.1)
        self.assertEqual(fw["display_mode"], "dashboard")

        # Once post-scroll hold expires, smoothly advances to 24h chart
        fw["update_display_mode"](42 + hold)
        self.assertEqual(fw["display_mode"], "24h chart")

        # A stale last_ticker_finished from a previous dashboard visit does NOT hold a new visit
        fw["display_mode"] = "dashboard"
        fw["display_mode_started"] = 200
        fw["last_ticker_finished"] = 42
        fw["update_display_mode"](200 + fw["DASHBOARD_MIN_SHOW_FOR"])
        self.assertEqual(fw["display_mode"], "24h chart")

        # Urgent ATH interrupt still breaks through during an active post-ticker hold
        fw["display_mode"] = "dashboard"
        fw["display_mode_started"] = 300
        fw["last_ticker_finished"] = 340
        fw["btc_ath_usd"] = 126080
        fw["record_btc_ath_price"](127500, 345)
        fw["time"].monotonic = lambda: 345
        fw["update_display_mode"](345)
        self.assertEqual(fw["display_mode"], "all time high")


class BitcoinObituariesTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()

    def test_normalization_date_price_and_smart_hybrid_selection(self):
        fw = self.firmware
        self.assertEqual(
            fw["_normalize_obituary_text"]("\u201cIt\u2019s over\u2026 caf\u00e9 \u2014 \u20ac100!\u201d"),
            "IT'S OVER... CAFE - EUR 100!",
        )
        self.assertEqual(fw["_format_obituary_date"]("2013-12-04"), "DEC 04 2013")
        self.assertEqual(fw["_format_obituary_date"]("2011-06-20T05:00:00Z"), "JUN 20 2011")
        self.assertEqual(fw["_format_obituary_date"]("invalid"), "")

        self.assertEqual(fw["_format_obituary_price"](0.11), "$0.11")
        self.assertEqual(fw["_format_obituary_price"](17.51), "$18")
        self.assertEqual(fw["_format_obituary_price"](1147.25), "$1,147")
        self.assertEqual(fw["_format_obituary_price"](52984.74), "$52,985")
        self.assertEqual(fw["_format_obituary_price"](1250000.0), "$1.25M")

        short_quote = "IT'S A BUBBLE. I HAVEN'T BEEN ABLE TO DO IT."
        long_quote = "A" * (fw["OBITUARY_QUOTE_MAX_CHARS"] + 25)
        short_rec = ("DEC 04 2013", 1147.25, "BLOOMBERG", "GREENSPAN SAYS BUBBLE", short_quote)
        long_rec = ("JUN 20 2011", 17.51, "FORBES", "SO, THAT'S THE END OF BITCOIN THEN", long_quote)
        no_quote_rec = ("OCT 15 2010", 0.11, "UNDERGROUND ECONOMIST", "WHY BITCOIN CAN'T BE A CURRENCY", "")

        # Smart Hybrid: <= 220 chars keeps full quote untouched; > 220 falls back to headline
        self.assertEqual(fw["_select_obituary_ticker_text"](short_rec), short_quote)
        self.assertEqual(fw["_select_obituary_ticker_text"](long_rec), "SO, THAT'S THE END OF BITCOIN THEN")
        self.assertEqual(fw["_select_obituary_ticker_text"](no_quote_rec), "WHY BITCOIN CAN'T BE A CURRENCY")

    def test_parse_primary_bitcoindeaths_and_fallback_bitcoinsdead(self):
        fw = self.firmware
        self.assertEqual(
            fw["_parse_obituary_year_counts"]({
                "obituariesByYear": {
                    "2010": 1,
                    "2011": 7,
                    "2012": 0,
                    "2009": 3,
                    "bad": 5,
                    "2013": True,
                }
            }),
            {2010: 1, 2011: 7},
        )
        self.assertIsNone(fw["_parse_obituary_year_counts"]({"obituariesByYear": {}}))

        primary_payload = {
            "totalObituaries": 515,
            "records": [
                {
                    "title": "Greenspan Says Bitcoin a Bubble",
                    "quote": "It\u2019s a bubble.",
                    "publication": "Bloomberg",
                    "statementDate": "2013-12-04",
                    "bitcoinPriceUsd": 1147.25,
                },
                {
                    "title": "Bad missing price",
                    "statementDate": "2014-01-01",
                    "bitcoinPriceUsd": None,
                },
            ],
        }
        parsed = fw["_parse_obituary_bitcoindeaths"](primary_payload)
        self.assertIsNotNone(parsed)
        total, records = parsed
        self.assertEqual(total, 515)
        self.assertEqual(len(records), 1)
        self.assertEqual(
            records[0],
            ("DEC 04 2013", 1147.25, "BLOOMBERG", "GREENSPAN SAYS BITCOIN A BUBBLE", "IT'S A BUBBLE.", None),
        )

        parsed_ranked = fw["_parse_obituary_bitcoindeaths"](primary_payload, start_num=30, step=-1)
        self.assertEqual(parsed_ranked[1][0][5], 30)

        fallback_payload = {
            "count": 517,
            "first": {
                "date": "2010-10-15",
                "publication": "The Underground Economist",
                "headline": "Why Bitcoin Can\u2019t Be A Currency",
                "priceAtDeathUsd": 0.11,
            },
            "latest": {
                "date": "2026-06-16",
                "publication": "Fox Business",
                "headline": "A Worthless Digital Asset",
                "priceAtDeathUsd": 65616.64,
            },
            "recent": [
                {
                    "date": "2026-06-16",
                    "publication": "Fox Business",
                    "headline": "A Worthless Digital Asset",
                    "priceAtDeathUsd": 65616.64,
                },
                {
                    "date": "2026-06-10",
                    "publication": "Forbes",
                    "headline": "Another Death",
                    "priceAtDeathUsd": 64000.0,
                },
            ],
            "biggestComeback": {
                "date": "2011-06-20",
                "publication": "Wired",
                "headline": "Rise And Fall",
                "priceAtDeathUsd": 17.51,
            },
        }
        fb = fw["_parse_obituary_bitcoinsdead"](fallback_payload)
        self.assertIsNotNone(fb)
        fb_total, fb_records = fb
        self.assertEqual(fb_total, 517)
        # Duplicate between latest and recent[0] is deduplicated, preserving ranked IDs
        self.assertEqual(len(fb_records), 4)
        self.assertEqual([r[5] for r in fb_records], [517, 516, 1, None])

    def test_fetch_computes_exact_chronological_ids_from_year_counts(self):
        fw = self.firmware
        stats_payload = {
            "totalObituaries": 515,
            "obituariesByYear": {"2010": 1, "2011": 7, "2013": 24},
        }
        year_records = [
            {
                "title": "First Entry",
                "quote": "Quote one.",
                "publication": "Bloomberg",
                "statementDate": "2013-12-04",
                "bitcoinPriceUsd": 1147.25,
            },
            {
                "title": "Second Entry",
                "quote": "Quote two.",
                "publication": "Forbes",
                "statementDate": "2013-11-27",
                "bitcoinPriceUsd": 948.41,
            },
        ]

        def make_url_router(year_override=None):
            def _get(url, timeout=8):
                resp = Mock(status_code=200)
                if url == fw["OBITUARY_STATS_URL"]:
                    resp.json.return_value = stats_payload
                elif "year=" in url:
                    resp.json.return_value = (
                        year_override
                        if year_override is not None
                        else {"totalObituaries": 515, "matched": 24, "records": year_records}
                    )
                else:
                    resp.json.return_value = {"totalObituaries": 515, "records": year_records}
                return resp
            return _get

        # Pick valid_years[2] -> 2013 (prior = 1 + 7 = 8), sort="oldest" (randint=1) -> #9, #10
        fw["matrixportal"].network.requests.get.side_effect = make_url_router()
        orig_randint = fw["random"].randint
        try:
            seq = iter([2, 1])
            fw["random"].randint = lambda a, b: next(seq)
            total, records = fw["fetch_obituary_batch"]()
            self.assertEqual(total, 515)
            self.assertEqual([r[5] for r in records], [9, 10])

            # Pick valid_years[2] -> 2013 (prior = 8, matched = 24), sort="newest" (randint=0) -> #32, #31
            seq = iter([2, 0])
            fw["random"].randint = lambda a, b: next(seq)
            total, records = fw["fetch_obituary_batch"]()
            self.assertEqual([r[5] for r in records], [32, 31])

            # If year query returns empty, unfiltered latest fallback uses #515, #514
            fw["matrixportal"].network.requests.get.side_effect = make_url_router(
                year_override={"totalObituaries": 515, "matched": 0, "records": []}
            )
            seq = iter([2, 0])
            fw["random"].randint = lambda a, b: next(seq)
            total, records = fw["fetch_obituary_batch"]()
            self.assertEqual([r[5] for r in records], [515, 514])
        finally:
            fw["random"].randint = orig_randint

    def test_fetch_fallback_chain_and_batch_refresh_policy(self):
        fw = self.firmware
        stats_fail_resp = Mock(status_code=503)
        empty_year_resp = Mock(status_code=200)
        empty_year_resp.json.return_value = {"totalObituaries": 515, "records": []}
        fail_resp = Mock(status_code=503)
        fallback_resp = Mock(status_code=200)
        fallback_resp.json.return_value = {
            "count": 517,
            "latest": {
                "date": "2026-06-16",
                "publication": "Fox Business",
                "headline": "A Worthless Digital Asset",
                "priceAtDeathUsd": 65616.64,
            },
        }
        fw["matrixportal"].network.requests.get.side_effect = [
            stats_fail_resp,
            empty_year_resp,
            fail_resp,
            fallback_resp,
        ]
        fw["update_obituary_data"](100)
        self.assertEqual(fw["obituary_total"], 517)
        self.assertEqual(len(fw["obituary_pool"]), 1)
        self.assertIsNotNone(fw["obituary_active"])
        self.assertEqual(fw["obituary_active"][5], 517)
        self.assertEqual(fw["matrixportal"].network.requests.get.call_count, 4)

        # Should not refetch before 6h if batch not exhausted
        fw["update_obituary_data"](100 + 600)
        self.assertEqual(fw["matrixportal"].network.requests.get.call_count, 4)

        # Once batch is exhausted and OBITUARY_MIN_BATCH_REFRESH has elapsed, fetches fresh batch
        stats_ok_resp = Mock(status_code=200)
        stats_ok_resp.json.return_value = {
            "totalObituaries": 518,
            "obituariesByYear": {"2026": 44},
        }
        primary_resp = Mock(status_code=200)
        primary_resp.json.return_value = {
            "totalObituaries": 518,
            "matched": 44,
            "records": [
                {
                    "title": "Bitcoin Is Over",
                    "quote": "It's over.",
                    "publication": "Twitter",
                    "statementDate": "2026-12-03",
                    "bitcoinPriceUsd": 52984.74,
                }
            ],
        }
        fw["matrixportal"].network.requests.get.side_effect = [stats_ok_resp, primary_resp]
        fw["obituary_shown_count"] = len(fw["obituary_pool"])
        fw["update_obituary_data"](100 + fw["OBITUARY_MIN_BATCH_REFRESH"])
        self.assertEqual(fw["obituary_total"], 518)
        self.assertEqual(fw["obituary_shown_count"], 0)
        self.assertEqual(fw["obituary_year_counts"], {2026: 44})
        self.assertIn(fw["obituary_pool"][0][5], (1, 44))

    def test_render_ticker_stepping_static_fallback_and_non_religious_headstone(self):
        fw = self.firmware
        rec = (
            "DEC 04 2013",
            1147.25,
            "BLOOMBERG",
            "GREENSPAN SAYS BITCOIN A BUBBLE",
            "IT'S A BUBBLE. YOU HAVE TO REALLY STRETCH YOUR IMAGINATION.",
            35,
        )
        fw["obituary_total"] = 515
        fw["obituary_pool"] = [rec]
        fw["obituary_active"] = rec
        fw["display_mode"] = "obituaries"
        fw["display_mode_started"] = 100.0

        # Ticker enabled (default), individual ID known -> OBIT #35/515 (white, red, gray)
        fw["OBITUARY_QUOTE_TICKER_ENABLED"] = True
        fw["render_network_stats"]("obituaries")
        pixels = fw["network_stats_bitmap"].pixels
        self.assertIn(fw["STATS_WHITE"], pixels.values())
        self.assertIn(fw["STATS_RED"], pixels.values())
        self.assertIn(fw["STATS_DIM"], pixels.values())
        self.assertIn(fw["STATS_ORANGE"], pixels.values())
        self.assertIn(fw["STATS_AMBER"], pixels.values())
        self.assertIn(fw["STATS_CYAN"], pixels.values())
        header_colors_with_id = {
            c for (x, y), c in pixels.items() if 1 <= y <= 5 and c != 0
        }
        self.assertEqual(
            header_colors_with_id,
            {fw["STATS_WHITE"], fw["STATS_RED"], fw["STATS_DIM"]},
        )

        # Snapshot static rows (header y=0..15, footer y=23..31)
        static_before = {
            (x, y): c for (x, y), c in pixels.items() if y <= 15 or y >= 23
        }
        band_initial = {
            (x, y): c for (x, y), c in pixels.items() if 16 <= y <= 22 and c != 0
        }
        self.assertTrue(band_initial)

        # During initial pause (1.2s), scroll stays anchored at x=2
        self.assertFalse(fw["step_obituary_ticker"](100.5))
        self.assertEqual(fw["obituary_ticker_last_x"], 2)

        # After pause, ticker advances left at 0.03s/px without touching static rows
        self.assertTrue(fw["step_obituary_ticker"](101.5))
        self.assertLess(fw["obituary_ticker_last_x"], 2)
        static_after = {
            (x, y): c for (x, y), c in fw["network_stats_bitmap"].pixels.items()
            if y <= 15 or y >= 23
        }
        self.assertEqual(static_before, static_after)

        # Fallback header when individual ID is unknown -> OBITUARIES: 515 (white + red, no gray /total)
        # Also tests static publisher fallback when quote ticker disabled
        fw["OBITUARY_QUOTE_TICKER_ENABLED"] = False
        fw["obituary_active"] = (
            "OCT 15 2010",
            0.11,
            "THE UNDERGROUND ECONOMIST ARCHIVE",
            "WHY BITCOIN CAN'T BE A CURRENCY",
            "",
            None,
        )
        fw["render_network_stats"]("obituaries")
        header_colors_no_id = {
            c for (x, y), c in fw["network_stats_bitmap"].pixels.items()
            if 1 <= y <= 5 and c != 0
        }
        self.assertEqual(header_colors_no_id, {fw["STATS_WHITE"], fw["STATS_RED"]})
        max_white_header_x = max(
            x for (x, y), c in fw["network_stats_bitmap"].pixels.items()
            if 1 <= y <= 5 and c == fw["STATS_WHITE"]
        )
        self.assertGreater(max_white_header_x, 35)
        self.assertFalse(fw["step_obituary_ticker"](105.0))
        self.assertEqual(fw["_obituary_screen_duration"](fw["obituary_active"]), fw["OBITUARY_SHOW_FOR"])
        band_static = {
            (x, y): c for (x, y), c in fw["network_stats_bitmap"].pixels.items()
            if 16 <= y <= 22 and c != 0
        }
        self.assertTrue(band_static)
        self.assertTrue(all(c == fw["STATS_WHITE"] for c in band_static.values()))

    def test_rotation_integration_randomizes_between_cycles_and_cloud_settings(self):
        fw = self.firmware
        rec_a = ("DEC 04 2013", 1147.25, "BLOOMBERG", "GREENSPAN BUBBLE", "IT'S A BUBBLE.")
        rec_b = ("DEC 03 2026", 52984.74, "TWITTER", "BITCOIN IS OVER", "IT'S OVER.")
        fw["obituary_total"] = 515
        fw["obituary_pool"] = [rec_a, rec_b]
        fw["obituary_active"] = rec_a
        fw["fear_greed_value"] = None
        fw["conf_display_chart_enabled"] = False
        fw["display_mode"] = "dashboard"
        fw["display_mode_started"] = 0

        # Advance past dashboard into obituaries
        fw["update_display_mode"](180)
        self.assertEqual(fw["display_mode"], "obituaries")
        dur = fw["_obituary_screen_duration"](rec_a)
        self.assertGreaterEqual(dur, 5.0)
        self.assertLessEqual(dur, fw["OBITUARY_TICKER_MAX_DURATION"])

        # Still on obituaries just before duration elapses
        fw["update_display_mode"](180 + dur - 0.1)
        self.assertEqual(fw["display_mode"], "obituaries")

        # Leaves obituaries, increments shown count, and rotates to the OTHER obituary
        fw["update_display_mode"](180 + dur + 0.1)
        self.assertEqual(fw["display_mode"], "dashboard")
        self.assertEqual(fw["obituary_shown_count"], 1)
        self.assertEqual(fw["obituary_active"], rec_b)

        # Cloud settings toggles for obituaries + optional quote ticker
        function = next(
            node for node in TREE.body
            if isinstance(node, ast.FunctionDef) and node.name == "fetch_cloud_settings"
        )
        compiled = compile(ast.Module(body=[function], type_ignores=[]), str(CODE_PATH), "exec")
        ns = firmware_namespace()
        for statement in function.body:
            if isinstance(statement, ast.Global):
                for name in statement.names:
                    ns.setdefault(name, 1)
        ns["api_chart_history_url"] = ""
        response = Mock(status_code=200)
        response.json.return_value = {
            "conf_display_obituary_enabled": False,
            "conf_display_obituary_quote_ticker_enabled": False,
        }
        ns["settings_url"] = "https://example.test/settings"
        ns["matrixportal"].network = SimpleNamespace(fetch=Mock(return_value=response))
        exec(compiled, ns)
        ns["fetch_cloud_settings"]()
        self.assertFalse(ns["OBITUARY_ENABLED"])
        self.assertFalse(ns["OBITUARY_QUOTE_TICKER_ENABLED"])


class NostrZapNotifierTests(unittest.TestCase):
    VALID_NPUB = "npub1sg6plzptd64u62a878hep2kev88swjh3tw00gjsfl8f237lmu63q0uf63m"
    OTHER_NPUB = "npub180cvv07tjdrrgpa0j7j7tmnyl2yr6yr7l8j4s3evf6u64th6gkwsyjh6w6"

    def setUp(self):
        self.firmware = firmware_namespace()

    @staticmethod
    def _mock_response(status_code=200, payload=None):
        resp = Mock(status_code=status_code)
        resp.json.return_value = payload
        return resp

    def test_npub_validation_and_loader_priority(self):
        fw = self.firmware
        is_valid = fw["_is_valid_npub"]
        self.assertTrue(is_valid(self.VALID_NPUB))
        self.assertTrue(is_valid("  " + self.VALID_NPUB.upper() + "  "))
        # Reject bad prefix, bad length, non-bech32 chars (b, i, o, 1), and non-strings
        self.assertFalse(is_valid(""))
        self.assertFalse(is_valid(None))
        self.assertFalse(is_valid(12345))
        self.assertFalse(is_valid("nsec1" + self.VALID_NPUB[5:]))
        self.assertFalse(is_valid(self.VALID_NPUB[:-1]))
        self.assertFalse(is_valid(self.VALID_NPUB[:-1] + "b"))
        self.assertFalse(is_valid(self.VALID_NPUB[:-1] + "o"))

        # Falls back to ZAP_OWNER_NPUB when settings.toml env is empty
        fw["os"].getenv.return_value = ""
        fw["ZAP_OWNER_NPUB"] = self.OTHER_NPUB
        self.assertTrue(fw["load_zap_owner_npub"]())
        self.assertEqual(fw["zap_owner_npub"], self.OTHER_NPUB)

        # settings.toml ZAP_OWNER_NPUB takes precedence over code default
        fw["os"].getenv.return_value = self.VALID_NPUB.upper()
        self.assertTrue(fw["load_zap_owner_npub"]())
        self.assertEqual(fw["zap_owner_npub"], self.VALID_NPUB)

        # Malformed npub cleanly disables zap counter
        fw["os"].getenv.return_value = "npub1notvalid"
        self.assertFalse(fw["load_zap_owner_npub"]())
        self.assertEqual(fw["zap_owner_npub"], "")

    def test_cloud_settings_accepts_zap_options_and_resets_on_npub_change(self):
        function = next(
            node for node in TREE.body
            if isinstance(node, ast.FunctionDef) and node.name == "fetch_cloud_settings"
        )
        compiled = compile(ast.Module(body=[function], type_ignores=[]), str(CODE_PATH), "exec")
        ns = firmware_namespace()
        for statement in function.body:
            if isinstance(statement, ast.Global):
                for name in statement.names:
                    ns.setdefault(name, 1)
        ns["api_chart_history_url"] = ""
        ns["zap_owner_npub"] = self.OTHER_NPUB
        ns["zap_stats_data"] = (500, 2, "24H", "OLD", None)
        ns["zap_seen_ids"].append("old-id")
        ns["zap_seen_initialized"] = True
        ns["last_zap_fetch"] = 100
        response = Mock(status_code=200)
        response.json.return_value = {
            "conf_display_zap_enabled": True,
            "conf_display_zap_alert_enabled": False,
            "conf_zap_stats_range": "7d",
            "conf_zap_owner_npub": self.VALID_NPUB,
        }
        ns["settings_url"] = "https://example.test/settings"
        ns["matrixportal"].network = SimpleNamespace(fetch=Mock(return_value=response))
        exec(compiled, ns)
        ns["fetch_cloud_settings"]()

        self.assertTrue(ns["ZAP_ENABLED"])
        self.assertFalse(ns["ZAP_ALERT_ENABLED"])
        self.assertEqual(ns["ZAP_STATS_RANGE"], "7d")
        self.assertEqual(ns["zap_owner_npub"], self.VALID_NPUB)
        # Switching npub clears stale stats & dedupe state
        self.assertIsNone(ns["zap_stats_data"])
        self.assertEqual(ns["zap_seen_ids"], [])
        self.assertFalse(ns["zap_seen_initialized"])
        self.assertIsNone(ns["last_zap_fetch"])

    def test_parse_stats_and_feed_handles_emojis_nip05_anon_and_bad_payloads(self):
        fw = self.firmware
        stats = fw["_parse_zap_stats_payload"]({
            "range": "24h",
            "received": {"sats": 42069, "count": 7},
            "profile": {"display_name": "\u26a1\U0001f919", "name": "jack", "nip05": "jack@primal.net"},
        })
        self.assertEqual(stats, (42069, 7, "24H", "JACK"))

        # Zero zaps is valid (confirms connected npub with 0 recent zaps)
        zero_stats = fw["_parse_zap_stats_payload"]({
            "received": {"sats": 0, "count": 0},
            "profile": {"nip05": "_@nostr.build"},
        }, range_key="7d")
        self.assertEqual(zero_stats, (0, 0, "7D", "NOSTR.BUILD"))

        # Malformed stats payloads return None
        self.assertIsNone(fw["_parse_zap_stats_payload"](None))
        self.assertIsNone(fw["_parse_zap_stats_payload"]({"received": {"sats": True, "count": 1}}))

        feed = fw["_parse_zap_feed_payload"]({
            "zaps": [
                {"id": "z1", "amount_sat": 2100, "sender": "aa11bb22cc33", "comment": "gm \u26a1", "anonymous": False},
                {"id": "z2", "amount_sat": 500, "sender": "dd44ee55ff66", "comment": "", "anonymous": True},
                {"id": "z3", "amount_sat": 100, "sender": "998877665544", "comment": "", "anonymous": False},
                {"id": "", "amount_sat": 100},
                {"id": "z4", "amount_sat": 0},
            ],
            "profiles": {
                "aa11bb22cc33": {"display_name": "\u26a1\u26a1", "nip05": "alice@example.com"},
            },
        })
        self.assertEqual(feed, [
            ("z1", 2100, "ALICE", "GM"),
            ("z2", 500, "ANON", ""),
            ("z3", 100, "NPUB..65544", ""),
        ])

    def test_sanitize_folds_latin_diacritics_and_skips_punctuation_only_names(self):
        fw = self.firmware
        self.assertEqual(fw["_sanitize_zap_label"]("⚡ Café José 日本 ₿"), "CAFE JOSE")
        self.assertEqual(fw["_sanitize_zap_label"]("Müller—Straße"), "MULLER-STRASSE")
        self.assertEqual(fw["_sanitize_zap_label"]("Łukasz & Søren"), "LUKASZ & SOREN")
        self.assertEqual(fw["_sanitize_zap_label"]("Ｓａｔｏｓｈｉ"), "SATOSHI")
        # NFD decomposed accents also fold cleanly
        self.assertEqual(fw["_sanitize_zap_label"]("Cafe\u0301"), "CAFE")

        # Display name that leaves only punctuation after stripping CJK/emoji falls back to name/npub
        feed = fw["_parse_zap_feed_payload"]({
            "zaps": [
                {"id": "z1", "amount_sat": 1337, "sender": "pk_accent"},
                {"id": "z2", "amount_sat": 4200, "sender": "pk_punct"},
                {"id": "z3", "amount_sat": 210, "sender": "npub1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq9k4m2"},
            ],
            "profiles": {
                "pk_accent": {"display_name": "⚡ Café José 日本 ₿", "name": "jose"},
                "pk_punct": {"display_name": "⚡ (日本) ⚡", "name": "satoshi_jp"},
                "npub1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq9k4m2": {
                    "display_name": "中本哲史",
                    "name": "サトシ",
                },
            },
        })
        self.assertEqual(feed, [
            ("z1", 1337, "CAFE JOSE", ""),
            ("z2", 4200, "SATOSHI_JP", ""),
            ("z3", 210, "NPUB..9K4M2", ""),
        ])

    def test_first_poll_seeds_silently_and_subsequent_poll_triggers_live_alerts(self):
        fw = self.firmware
        fw["zap_owner_npub"] = self.VALID_NPUB
        # Even if configured below 60s, minimum 60s zap.observer cadence is enforced
        fw["ZAP_POLL_INTERVAL"] = 15

        stats_r1 = self._mock_response(200, {
            "range": "24h",
            "received": {"sats": 1000, "count": 2},
            "profile": {"name": "jack"},
        })
        feed_r1 = self._mock_response(200, {
            "zaps": [
                {"id": "z2", "amount_sat": 600, "sender": "pub2", "comment": "nice", "anonymous": False},
                {"id": "z1", "amount_sat": 400, "sender": "pub1", "comment": "", "anonymous": False},
            ],
            "profiles": {
                "pub2": {"display_name": "Bob"},
                "pub1": {"name": "Alice"},
            },
        })
        fw["matrixportal"].network.requests.get.side_effect = [stats_r1, feed_r1]

        fw["update_zap_stats"](10)
        self.assertEqual(fw["zap_stats_data"], (1000, 2, "24H", "JACK", (600, "BOB", "NICE")))
        self.assertTrue(fw["zap_seen_initialized"])
        self.assertEqual(fw["zap_seen_ids"], ["z1", "z2"])
        # Initial boot poll must NOT fire stale zap alerts
        self.assertEqual(fw["zap_pending_alerts"], [])
        stats_r1.close.assert_called_once()
        feed_r1.close.assert_called_once()

        # Polling before 60s minimum interval is skipped
        fw["update_zap_stats"](55)
        self.assertEqual(fw["matrixportal"].network.requests.get.call_count, 2)

        # Second poll at t=70 (>= 60s later) discovers two fresh zaps (newest first in feed)
        stats_r2 = self._mock_response(200, {
            "range": "24h",
            "received": {"sats": 3600, "count": 4},
            "profile": {"name": "jack"},
        })
        feed_r2 = self._mock_response(200, {
            "zaps": [
                {"id": "z4", "amount_sat": 2100, "sender": "pub4", "comment": "gm", "anonymous": False},
                {"id": "z3", "amount_sat": 500, "sender": "pub3", "comment": "", "anonymous": True},
                {"id": "z2", "amount_sat": 600, "sender": "pub2", "comment": "nice", "anonymous": False},
            ],
            "profiles": {"pub4": {"display_name": "Satoshi"}},
        })
        fw["matrixportal"].network.requests.get.side_effect = [stats_r2, feed_r2]

        fw["update_zap_stats"](70)
        self.assertEqual(fw["zap_stats_data"], (3600, 4, "24H", "JACK", (2100, "SATOSHI", "GM")))
        # Queued chronologically: z3 first, then z4
        self.assertEqual(fw["zap_pending_alerts"], [
            (500, "ANON", ""),
            (2100, "SATOSHI", "GM"),
        ])

    def test_live_zap_alert_interrupt_drains_queue_and_yields_to_ath(self):
        fw = self.firmware
        fw["conf_display_chart_enabled"] = False
        fw["FEAR_GREED_ENABLED"] = False
        fw["HALVING_ENABLED"] = False
        fw["MEMPOOL_ENABLED"] = False
        fw["DIFFICULTY_ENABLED"] = False
        fw["BLOCK_1M_ENABLED"] = False
        fw["HASHRATE_ENABLED"] = False
        fw["LIGHTNING_ENABLED"] = False
        fw["BTC_HISTORY_ENABLED"] = False
        fw["ZAP_ALERT_DURATION"] = 12
        fw["zap_pending_alerts"].extend([
            (500, "ANON", ""),
            (2100, "SATOSHI", "GM"),
        ])

        # Immediately interrupts dashboard for first alert
        fw["update_display_mode"](10)
        self.assertEqual(fw["display_mode"], "zap alert")
        self.assertEqual(fw["zap_active_alert"], (500, "ANON", ""))
        self.assertFalse(fw["network_stats_grid"].hidden)
        self.assertTrue(fw["matrixportal"].display.root_group[0].hidden)

        # Holds for ZAP_ALERT_DURATION (12s)
        fw["update_display_mode"](21)
        self.assertEqual(fw["display_mode"], "zap alert")
        self.assertEqual(fw["zap_active_alert"], (500, "ANON", ""))

        # Advances seamlessly to second queued alert at t=22
        fw["update_display_mode"](22)
        self.assertEqual(fw["display_mode"], "zap alert")
        self.assertEqual(fw["zap_active_alert"], (2100, "SATOSHI", "GM"))

        # ATH breakout preempts zap alert without losing it (re-queued at front)
        fw["record_btc_ath_price"](130000, 25)
        fw["time"].monotonic = lambda: 25
        fw["update_display_mode"](25)
        self.assertEqual(fw["display_mode"], "all time high")
        self.assertEqual(fw["zap_pending_alerts"], [(2100, "SATOSHI", "GM")])

        # After ATH finishes (15s), the preserved zap alert resumes and then returns to dashboard
        fw["time"].monotonic = lambda: 40
        fw["update_display_mode"](40)
        self.assertEqual(fw["display_mode"], "dashboard")
        fw["update_display_mode"](41)
        self.assertEqual(fw["display_mode"], "zap alert")
        self.assertEqual(fw["zap_active_alert"], (2100, "SATOSHI", "GM"))
        fw["update_display_mode"](53)
        self.assertEqual(fw["display_mode"], "dashboard")
        self.assertIsNone(fw["zap_active_alert"])

    def test_rotation_includes_zap_stats_when_configured_and_skips_when_unset(self):
        fw = self.firmware
        fw["conf_display_chart_enabled"] = False
        fw["FEAR_GREED_ENABLED"] = False
        fw["HALVING_ENABLED"] = False
        fw["MEMPOOL_ENABLED"] = False
        fw["DIFFICULTY_ENABLED"] = False
        fw["BLOCK_1M_ENABLED"] = False
        fw["HASHRATE_ENABLED"] = False
        fw["LIGHTNING_ENABLED"] = False
        fw["BTC_HISTORY_ENABLED"] = False

        # Without npub, stays on dashboard
        fw["update_display_mode"](180)
        self.assertEqual(fw["display_mode"], "dashboard")

        # With configured npub & stats (15s slot -> 165s dashboard)
        fw["zap_owner_npub"] = self.VALID_NPUB
        fw["zap_stats_data"] = (21450, 14, "24H", "JACK", (2100, "ALICE", ""))
        fw["display_mode_started"] = 0
        for ts, expected in ((0, "dashboard"), (164.9, "dashboard"), (165, "zap stats"), (180, "dashboard")):
            fw["update_display_mode"](ts)
            self.assertEqual(fw["display_mode"], expected, f"at t={ts}")

    def test_render_zap_stats_and_alert_screens_palette_formatting_and_previews(self):
        fw = self.firmware
        self.assertEqual(fw["_format_zap_sats"](0), "0")
        self.assertEqual(fw["_format_zap_sats"](21450), "21450")
        self.assertEqual(fw["_format_zap_sats"](100000), "100K")
        self.assertEqual(fw["_format_zap_sats"](125400), "125.4K")
        self.assertEqual(fw["_format_zap_sats"](1250000), "1.25M")
        self.assertEqual(fw["_format_zap_sats"](12500000), "12.5M")

        # Stats screen with zaps uses purple header, amber bolt/range, white hero, cyan count, green latest zap
        # and omits the owner handle from the top bar (no cyan pixels in rows 0..6) and tiny bolt from bottom row
        fw["render_zap_stats_screen"](fw["ZAP_PHOTO_SAMPLE"])
        pix = fw["network_stats_bitmap"].pixels
        colors = set(pix.values())
        self.assertTrue({
            fw["STATS_PURPLE"], fw["STATS_AMBER"], fw["STATS_WHITE"],
            fw["STATS_CYAN"], fw["STATS_GREEN"],
        }.issubset(colors))
        top_bar_colors = {c for (x, y), c in pix.items() if y <= 6}
        self.assertNotIn(fw["STATS_CYAN"], top_bar_colors)
        bottom_colors = {c for (x, y), c in pix.items() if y >= 26}
        self.assertNotIn(fw["STATS_AMBER"], bottom_colors)
        for y0, y1 in ((1, 5), (9, 22), (26, 30)):
            xs = [x for (x, y), c in pix.items() if y0 <= y <= y1 and c != 0]
            self.assertLessEqual(abs(min(xs) - (63 - max(xs))), 1)

        # Stats screen with 0 zaps shows ZAP.OBSERVER attribution in dim gray
        fw["render_zap_stats_screen"]((0, 0, "24H", "CHESTER", None))
        self.assertIn(fw["STATS_DIM"], fw["network_stats_bitmap"].pixels.values())

        # Alert mini bolt silhouette is 180-degree symmetric (matching left/right edges)
        bolt_icon = fw["ZAP_MINI_BOLT_ICON"]
        bolt_h, bolt_w = len(bolt_icon), len(bolt_icon[0])
        for ry in range(bolt_h):
            for rx in range(bolt_w):
                self.assertEqual(
                    bolt_icon[ry][rx] != ".",
                    bolt_icon[bolt_h - 1 - ry][bolt_w - 1 - rx] != ".",
                )

        # Alert screen renders symmetric purple/amber frame, sharp bolt, and centered rows across all amounts
        for sample in (
            (4, "BOB", ""),
            (2100, "CHESTER", "GM"),
            (125400, "VERY_LONG_NOSTR_HANDLE", ""),
            (1250000, "SATOSHI", ""),
        ):
            fw["render_zap_alert_screen"](sample)
            pix = fw["network_stats_bitmap"].pixels
            self.assertEqual(pix[(2, 0)], fw["STATS_AMBER"])
            self.assertEqual(pix[(32, 0)], fw["STATS_PURPLE"])
            self.assertEqual(pix[(2, 31)], fw["STATS_AMBER"])
            self.assertEqual(pix[(32, 31)], fw["STATS_PURPLE"])
            self.assertEqual(pix[(61, 31)], fw["STATS_AMBER"])
            hero_colors = {c for (x, y), c in pix.items() if 10 <= y <= 21}
            self.assertIn(fw["STATS_AMBER"], hero_colors)
            self.assertIn(fw["STATS_WHITE"], hero_colors)
            self.assertIn(fw["STATS_CYAN"], pix.values())
            for y0, y1 in ((0, 0), (2, 6), (10, 21), (25, 29), (31, 31)):
                xs = [x for (x, y), c in pix.items() if y0 <= y <= y1 and c != 0]
                self.assertLessEqual(abs(min(xs) - (63 - max(xs))), 1)

        # Alert bottom row shows sender directly (no "FROM " prefix) so longer handles fit
        fw["render_zap_alert_screen"]((2100, "CHESTER", "GM"))
        sender_xs = [
            x for (x, y), c in fw["network_stats_bitmap"].pixels.items()
            if 25 <= y <= 29 and c != 0
        ]
        expected_w, _ = fw["_measure_ink_bounds"](fw["chart_loading_font"], "CHESTER", tight=True)
        self.assertEqual(max(sender_xs) - min(sender_xs) + 1, expected_w)

        # Truncation with ellipsis trims long handles cleanly without trailing separators or bare "..."
        font = fw["chart_loading_font"]
        self.assertEqual(
            fw["_truncate_bitmap_text"](font, "ALICE SATOSHI", 60, tight=True, ellipsis="..."),
            "ALICE SATOSHI",
        )
        long_trimmed = fw["_truncate_bitmap_text"](
            font, "VERY_LONG_NOSTR_HANDLE", 60, tight=True, ellipsis="..."
        )
        self.assertTrue(long_trimmed.endswith("..."))
        self.assertFalse(long_trimmed[:-3].endswith(("_", " ", ".", "-")))
        self.assertLessEqual(fw["_measure_ink_bounds"](font, long_trimmed, tight=True)[0], 60)
        sep_trimmed = fw["_truncate_bitmap_text"](
            font, "VERY_LONG", 23, tight=True, ellipsis="..."
        )
        self.assertEqual(sep_trimmed, "VERY...")
        tiny_trimmed = fw["_truncate_bitmap_text"](
            font, "CHESTER", 7, tight=True, ellipsis="..."
        )
        self.assertNotEqual(tiny_trimmed, "...")
        self.assertLessEqual(fw["_measure_ink_bounds"](font, tiny_trimmed, tight=True)[0], 7)

        # Night dimming scales Nostr purple cleanly
        fw["apply_dim_level"](2)
        self.assertEqual(
            fw["network_stats_palette"][fw["STATS_PURPLE"]],
            fw["dim_color"](0xA855F7, 2),
        )

        # Photo mode and preview alert work without a live npub
        fw["ZAP_PHOTO_MODE"] = True
        fw["update_display_mode"](10)
        self.assertEqual(fw["display_mode"], "zap stats")
        fw["ZAP_PHOTO_MODE"] = False
        fw["ZAP_PREVIEW_ALERT"] = (2100, "CHESTER", "GM")
        fw["update_display_mode"](20)
        self.assertEqual(fw["display_mode"], "zap alert")


class ChristmasThemeTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()

    def _set_date(self, month, day, year=2026):
        self.firmware["get_local_time_struct"].return_value = SimpleNamespace(
            tm_year=year, tm_mon=month, tm_mday=day, tm_hour=12, tm_min=0
        )

    def test_season_window_unsynced_clock_and_wraparound(self):
        fw = self.firmware
        self._set_date(6, 15)
        self.assertFalse(fw["update_xmas_season"](0, force=True))
        self._set_date(12, 8)
        self.assertTrue(fw["update_xmas_season"](0, force=True))
        self._set_date(12, 27)
        self.assertFalse(fw["update_xmas_season"](0, force=True))
        self._set_date(12, 8, year=2000)
        self.assertFalse(fw["update_xmas_season"](0, force=True))
        fw["XMAS_SEASON_START"] = (12, 20)
        fw["XMAS_SEASON_END"] = (1, 6)
        self._set_date(1, 2)
        self.assertTrue(fw["update_xmas_season"](0, force=True))
        fw["XMAS_ENABLED"] = False
        self.assertFalse(fw["update_xmas_season"](0, force=True))

    def test_season_check_is_cached_between_intervals(self):
        fw = self.firmware
        self._set_date(12, 8)
        self.assertTrue(fw["update_xmas_season"](0))
        self._set_date(6, 15)
        self.assertTrue(fw["update_xmas_season"](30))
        self.assertFalse(fw["update_xmas_season"](30 + fw["XMAS_SEASON_CHECK_INTERVAL"]))

    def test_days_left_countdown(self):
        days_left = self.firmware["_xmas_days_left"]
        self.assertEqual(days_left((12, 8)), 17)
        self.assertEqual(days_left((12, 24)), 1)
        self.assertEqual(days_left((12, 25)), 0)
        self.assertEqual(days_left((12, 26)), 0)
        self.assertEqual(days_left((11, 30)), 25)
        self.assertEqual(days_left((1, 2)), 0)

    def test_rotation_shows_christmas_in_season_only(self):
        fw = self.firmware
        fw["XMAS_CUTSCENES_ENABLED"] = False
        fw["conf_display_chart_enabled"] = False
        fw["FEAR_GREED_ENABLED"] = False
        self._set_date(12, 8)
        fw["update_display_mode"](0)
        self.assertEqual(fw["display_mode"], "dashboard")
        dashboard_for = fw["FEAR_GREED_SHOW_EVERY"] - fw["XMAS_SHOW_FOR"]
        fw["update_display_mode"](dashboard_for)
        self.assertEqual(fw["display_mode"], "christmas")
        self.assertFalse(fw["network_stats_grid"].hidden)
        self.assertGreater(len(fw["network_stats_bitmap"].pixels), 200)
        fw["update_display_mode"](dashboard_for + fw["XMAS_SHOW_FOR"])
        self.assertEqual(fw["display_mode"], "dashboard")

        out_of_season = firmware_namespace()
        out_of_season["conf_display_chart_enabled"] = False
        out_of_season["FEAR_GREED_ENABLED"] = False
        for t in range(0, 400, 10):
            out_of_season["update_display_mode"](t)
            self.assertNotEqual(out_of_season["display_mode"], "christmas")

    def test_animation_keeps_scene_intact_for_every_date_variant(self):
        for date in ((12, 8), (12, 24), (12, 25)):
            fw = firmware_namespace()
            random.seed(3)
            fw["XMAS_PREVIEW_DATE"] = date
            fw["display_mode"] = "christmas"
            fw["display_mode_started"] = 0.0
            fw["render_network_stats"]("christmas")
            scene = bytes(fw["xmas_scene"])
            bitmap = fw["network_stats_bitmap"]
            moving = {
                (fw["XMAS_TREE_X"] + lx, fw["XMAS_TREE_Y"] + ly) for lx, ly in fw["XMAS_LIGHTS"]
            }
            moving.add((
                fw["XMAS_TREE_X"] + fw["XMAS_STAR_CENTER"][0],
                fw["XMAS_TREE_Y"] + fw["XMAS_STAR_CENTER"][1],
            ))
            for frame in range(300):
                self.assertTrue(fw["_step_xmas_screen"](frame * 0.08))
                for y in range(8, 32):
                    for x in range(64):
                        if (x, y) in moving:
                            continue
                        before = scene[y * 64 + x]
                        now = bitmap[x, y]
                        if before:
                            self.assertEqual(now, before, f"{date} frame {frame} pixel {(x, y)}")
                        else:
                            self.assertIn(now, (0, fw["STATS_WHITE"], fw["STATS_DIM"]))
            self.assertLessEqual(max(fw["xmas_pile"]), fw["XMAS_SNOW_PILE_MAX"])
            # A long stall between frames moves flakes by at most the clamped step
            self.assertTrue(fw["_step_xmas_screen"](300 * 0.08 + 30))

    def test_frames_are_rate_limited(self):
        fw = self.firmware
        fw["XMAS_PREVIEW_DATE"] = (12, 8)
        fw["display_mode"] = "christmas"
        fw["display_mode_started"] = 0.0
        fw["render_network_stats"]("christmas")
        self.assertTrue(fw["step_xmas"](1.0))
        self.assertFalse(fw["step_xmas"](1.0 + fw["XMAS_FRAME_INTERVAL"] / 2))
        self.assertFalse(fw["step_xmas"](1.0 + fw["XMAS_FRAME_INTERVAL"] * 0.7))
        self.assertTrue(fw["step_xmas"](1.0 + fw["XMAS_FRAME_INTERVAL"]))
        self.assertTrue(fw["xmas_animating"]())

    def test_dashboard_snow_layer_visibility_and_flakes(self):
        fw = self.firmware
        fw["XMAS_CUTSCENES_ENABLED"] = False
        snow_grid = SimpleNamespace(hidden=True)
        fw["xmas_snow_grid"] = snow_grid
        fw["xmas_snow_bitmap"] = Bitmap()
        fw["matrixportal"].display.root_group.append(snow_grid)
        fw["conf_display_chart_enabled"] = False
        fw["FEAR_GREED_ENABLED"] = False

        self._set_date(6, 15)
        fw["update_display_mode"](0)
        self.assertTrue(snow_grid.hidden)
        self.assertFalse(fw["step_xmas"](1))

        self._set_date(12, 8)
        fw["update_xmas_season"](0, force=True)
        fw["update_display_mode"](1)
        self.assertEqual(fw["display_mode"], "dashboard")
        self.assertFalse(snow_grid.hidden)
        for frame in range(100):
            fw["step_xmas"](2 + frame * 0.08)
        lit = [pos for pos, value in fw["xmas_snow_bitmap"].pixels.items() if value]
        self.assertLessEqual(len(lit), fw["XMAS_DASHBOARD_SNOWFLAKES"])

        dashboard_for = fw["FEAR_GREED_SHOW_EVERY"] - fw["XMAS_SHOW_FOR"]
        fw["update_display_mode"](dashboard_for + 1)
        self.assertEqual(fw["display_mode"], "christmas")
        self.assertTrue(snow_grid.hidden)

        fw["XMAS_DASHBOARD_SNOW"] = False
        fw["update_display_mode"](dashboard_for + 1 + fw["XMAS_SHOW_FOR"])
        self.assertEqual(fw["display_mode"], "dashboard")
        self.assertTrue(snow_grid.hidden)

    def test_snow_palette_follows_night_dimming(self):
        fw = self.firmware
        fw["xmas_snow_palette"] = [0, 0]
        fw["apply_dim_level"](3)
        self.assertEqual(
            fw["xmas_snow_palette"][1], fw["dim_color"](fw["XMAS_DASHBOARD_SNOW_COLOR"], 3)
        )


class ChristmasCutsceneTests(unittest.TestCase):
    def setUp(self):
        self.firmware = firmware_namespace()
        self.firmware["conf_display_chart_enabled"] = False
        self.firmware["FEAR_GREED_ENABLED"] = False
        self.firmware["get_local_time_struct"].return_value = SimpleNamespace(
            tm_year=2026, tm_mon=12, tm_mday=8, tm_hour=12, tm_min=0
        )

    def test_dashboard_only_mode_brackets_the_rotation(self):
        fw = self.firmware
        fw["XMAS_CUTSCENE_EVERY_SCREEN"] = False
        fw["last_displayed_block_height"] = 940000
        fw["update_display_mode"](0)
        self.assertEqual(fw["display_mode"], "dashboard")
        t = float(fw["DASHBOARD_MIN_SHOW_FOR"]) + 200
        fw["update_display_mode"](t)
        self.assertEqual(fw["display_mode"], fw["XMAS_CUTSCENE_MODE"])
        self.assertEqual(fw["xmas_cutscene_kind"], "sleigh")
        self.assertFalse(fw["network_stats_grid"].hidden)
        fw["update_display_mode"](t + fw["XMAS_CUTSCENE_DURATION"] - 0.1)
        self.assertEqual(fw["display_mode"], fw["XMAS_CUTSCENE_MODE"])
        t += fw["XMAS_CUTSCENE_DURATION"]
        fw["update_display_mode"](t)
        self.assertEqual(fw["display_mode"], "christmas")
        t += fw["XMAS_SHOW_FOR"]
        fw["update_display_mode"](t)
        self.assertEqual(fw["display_mode"], "supply")
        seen = []
        for _ in range(40):
            t += 30
            fw["update_display_mode"](t)
            seen.append(fw["display_mode"])
            if fw["display_mode"] == fw["XMAS_CUTSCENE_MODE"]:
                break
        self.assertEqual(seen[-1], fw["XMAS_CUTSCENE_MODE"])
        self.assertEqual(fw["xmas_cutscene_kind"], "fireplace")
        fw["update_display_mode"](t + fw["XMAS_CUTSCENE_DURATION"])
        self.assertEqual(fw["display_mode"], "dashboard")
        self.assertIsNone(fw["xmas_cutscene_kind"])

    def test_cutscene_between_every_screen_each_one_different(self):
        fw = self.firmware
        fw["last_displayed_block_height"] = 940000
        fw["mempool_fees"] = (4, 8, 15)
        fw["difficulty_data"] = (65.0, 2.1, 700, 4.8)
        fw["hashrate_data"] = (980.5, 145.1, (950.0, 980.5))
        fw["lightning_data"] = (3754, 16230, 32518)
        sequence = []
        kinds = []
        t = 0.0
        while t < 1200:
            fw["update_display_mode"](t)
            if not sequence or sequence[-1] != fw["display_mode"]:
                sequence.append(fw["display_mode"])
                if fw["display_mode"] == fw["XMAS_CUTSCENE_MODE"]:
                    kinds.append(fw["xmas_cutscene_kind"])
            t += 0.5
        cut = fw["XMAS_CUTSCENE_MODE"]
        # Every change of screen goes through exactly one cut scene
        for before, after in zip(sequence, sequence[1:]):
            self.assertTrue(before == cut or after == cut, (before, after))
        self.assertIn("christmas", sequence)
        self.assertIn("mempool", sequence)
        # Scenes play in turn: 16 in a row are all different
        self.assertGreaterEqual(len(kinds), 16)
        self.assertEqual(len(set(kinds[:16])), 16)
        self.assertEqual(kinds[:16], list(fw["XMAS_CUTSCENES"]))

    def test_no_cutscenes_out_of_season_or_when_disabled(self):
        for disable in ("season", "flag"):
            fw = firmware_namespace()
            fw["conf_display_chart_enabled"] = False
            fw["FEAR_GREED_ENABLED"] = False
            fw["last_displayed_block_height"] = 940000
            if disable == "flag":
                fw["get_local_time_struct"].return_value = SimpleNamespace(
                    tm_year=2026, tm_mon=12, tm_mday=8, tm_hour=12, tm_min=0
                )
                fw["XMAS_CUTSCENES_ENABLED"] = False
            for t in range(0, 600, 5):
                fw["update_display_mode"](t)
                self.assertNotEqual(fw["display_mode"], fw["XMAS_CUTSCENE_MODE"], disable)

    def test_zap_alert_preempts_a_cutscene(self):
        fw = self.firmware
        fw["update_display_mode"](0)
        fw["update_display_mode"](200)
        self.assertEqual(fw["display_mode"], fw["XMAS_CUTSCENE_MODE"])
        fw["ZAP_ENABLED"] = True
        fw["ZAP_ALERT_ENABLED"] = True
        fw["zap_pending_alerts"].append((2100, "ALICE", "GM"))
        fw["update_display_mode"](201)
        self.assertEqual(fw["display_mode"], "zap alert")

    def test_every_cutscene_draws_inside_the_panel_for_its_whole_length(self):
        fw = self.firmware
        fw["display_mode"] = fw["XMAS_CUTSCENE_MODE"]
        bitmap = fw["network_stats_bitmap"]
        for kind in fw["XMAS_CUTSCENES"]:
            random.seed(1)
            fw["start_xmas_cutscene"]()
            fw["xmas_cutscene_kind"] = kind
            fw["display_mode_started"] = 0.0
            lit_counts = []
            for frame in range(int(fw["XMAS_CUTSCENE_DURATION"] / 0.08) + 1):
                self.assertTrue(fw["_step_xmas_cutscene"](frame * 0.08))
                lit_counts.append(len([v for v in bitmap.pixels.values() if v]))
            self.assertGreater(max(lit_counts), 40, kind)

    def test_santa_laughs_and_presents_land_on_their_rows(self):
        fw = self.firmware
        fw["display_mode"] = fw["XMAS_CUTSCENE_MODE"]
        bitmap = fw["network_stats_bitmap"]
        fw["start_xmas_cutscene"]()
        fw["xmas_cutscene_kind"] = "santa"
        fw["display_mode_started"] = 0.0
        fw["_step_xmas_cutscene"](0.3)
        self.assertFalse(any(x >= 30 and v in (fw["STATS_RED"], fw["STATS_GREEN"]) for (x, _), v in bitmap.pixels.items()))
        fw["_step_xmas_cutscene"](2.3)
        right_side = {v for (x, _), v in bitmap.pixels.items() if x >= 30}
        self.assertTrue({fw["STATS_RED"], fw["STATS_GREEN"]} <= right_side)

        fw["xmas_cutscene_kind"] = "presents"
        fw["xmas_cutscene_seeds"] = []
        fw["_step_xmas_cutscene"](3.4)
        for art, scale, left_x, bottom_y, _ in fw["XMAS_PRESENT_DROPS"]:
            column = left_x + scale * (len(art[-1]) // 2)
            self.assertNotEqual(bitmap[column, bottom_y], 0, (left_x, bottom_y))


    def _enter_cutscene(self):
        fw = self.firmware
        fw["last_displayed_block_height"] = 940000
        fw["update_display_mode"](0)
        t = float(fw["DASHBOARD_MIN_SHOW_FOR"]) + 200
        fw["update_display_mode"](t)
        self.assertEqual(fw["display_mode"], fw["XMAS_CUTSCENE_MODE"])
        return t

    def test_frames_are_pushed_whole_and_auto_refresh_comes_back(self):
        fw = self.firmware
        display = fw["matrixportal"].display
        display.auto_refresh = True
        display.refresh = Mock()
        t = self._enter_cutscene()
        self.assertTrue(fw["step_xmas"](t))
        self.assertFalse(display.auto_refresh)
        self.assertTrue(fw["step_xmas"](t + fw["XMAS_CUTSCENE_FRAME_INTERVAL"]))
        self.assertEqual(display.refresh.call_count, 2)
        # Cut scene -> Christmas screen: still whole frames
        t += fw["XMAS_CUTSCENE_DURATION"]
        fw["update_display_mode"](t)
        self.assertEqual(fw["display_mode"], "christmas")
        self.assertTrue(fw["step_xmas"](t))
        self.assertFalse(display.auto_refresh)
        self.assertEqual(display.refresh.call_count, 3)
        # The frame-rate line is logged when the cut scene ends
        logged = [str(c.args[0]) for c in fw["timed_print"].call_args_list if c.args]
        self.assertTrue(any(line.startswith("Cut scene sleigh: 2 frames") for line in logged), logged)
        # Christmas -> cut scene -> next screen: auto-refresh is back on
        t += fw["XMAS_SHOW_FOR"]
        fw["update_display_mode"](t)
        self.assertEqual(fw["display_mode"], fw["XMAS_CUTSCENE_MODE"])
        t += fw["XMAS_CUTSCENE_DURATION"]
        fw["update_display_mode"](t)
        self.assertNotIn(fw["display_mode"], ("christmas", fw["XMAS_CUTSCENE_MODE"]))
        fw["step_xmas"](t)
        self.assertTrue(display.auto_refresh)

    def test_nanosecond_clock_keeps_frames_moving_at_long_uptime(self):
        fw = self.firmware
        t = self._enter_cutscene()
        clock = [7 * 86400 * 1000000000]
        fw["time"].monotonic_ns = lambda: clock[0]
        steps = 0
        for _ in range(20):
            # The float clock is stuck at one value, as it is after a week of uptime
            if fw["step_xmas"](t):
                steps += 1
            clock[0] += 50000000
        self.assertEqual(steps, 20)
        elapsed = (clock[0] - fw["xmas_cutscene_started_ns"]) / 1e9
        self.assertAlmostEqual(elapsed, 1.0, places=6)

    def test_loop_sleeps_until_next_frame_and_holds_fetches(self):
        fw = self.firmware
        fw["update_display_mode"](0)
        self.assertFalse(fw["xmas_hold_fetches"]())
        t = self._enter_cutscene()
        self.assertTrue(fw["xmas_hold_fetches"]())
        self.assertEqual(fw["xmas_next_frame_delay"](t), 0.0)
        fw["step_xmas"](t)
        self.assertAlmostEqual(fw["xmas_next_frame_delay"](t + 0.02), fw["XMAS_CUTSCENE_FRAME_INTERVAL"] - 0.02)
        self.assertEqual(fw["xmas_next_frame_delay"](t + 1.0), 0.0)
        fw["XMAS_HOLD_FETCHES_IN_CUTSCENE"] = False
        self.assertFalse(fw["xmas_hold_fetches"]())


    def test_sprite_drawing_matches_pixel_drawing_in_every_cutscene(self):
        plain = self.firmware
        fast = firmware_namespace()
        fast["bitmaptools"] = fake_bitmaptools()
        fast["displayio"] = SimpleNamespace(Bitmap=FakeSpriteBitmap)
        for fw in (plain, fast):
            fw["display_mode"] = fw["XMAS_CUTSCENE_MODE"]
        for kind in plain["XMAS_CUTSCENES"]:
            for fw in (plain, fast):
                random.seed(7)
                fw["start_xmas_cutscene"]()
                fw["xmas_cutscene_kind"] = kind
                fw["display_mode_started"] = 0.0
            for step in range(int(plain["XMAS_CUTSCENE_DURATION"] / 0.25) + 1):
                t = step * 0.25
                frames = []
                for fw in (plain, fast):
                    fw["xmas_cutscene_last_frame"] = None
                    fw["_step_xmas_cutscene"](t)
                    frames.append(lit_pixels(fw["network_stats_bitmap"]))
                self.assertEqual(frames[0], frames[1], f"{kind} at {t}s")
        self.assertGreater(len(fast["xmas_sprite_cache"]), 20)
        self.assertEqual(set(fast["xmas_background_cache"]), set(fast["XMAS_BACKGROUND_SCENES"]))

    def test_sprite_text_matches_pixel_text_on_the_christmas_screen(self):
        for date in ((12, 8), (12, 24), (12, 25)):
            screens = []
            for use_tools in (False, True):
                fw = firmware_namespace()
                if use_tools:
                    fw["bitmaptools"] = fake_bitmaptools()
                    fw["displayio"] = SimpleNamespace(Bitmap=FakeSpriteBitmap)
                fw["XMAS_PREVIEW_DATE"] = date
                fw["render_xmas_screen"](fw["_xmas_today"]())
                screens.append(lit_pixels(fw["network_stats_bitmap"]))
            self.assertEqual(screens[0], screens[1], date)
            self.assertGreater(len(screens[0]), 100)

    def test_schedule_check_is_skipped_mid_cutscene_and_throttled_on_christmas(self):
        fw = self.firmware
        t = self._enter_cutscene()
        self.assertTrue(fw["xmas_skip_mode_check"](t + 1.0))
        fw["zap_pending_alerts"].append((21, "BOB", "HI"))
        self.assertFalse(fw["xmas_skip_mode_check"](t + 1.1))
        fw["zap_pending_alerts"].clear()
        t += fw["XMAS_CUTSCENE_DURATION"]
        fw["update_display_mode"](t)
        self.assertEqual(fw["display_mode"], "christmas")
        self.assertTrue(fw["xmas_skip_mode_check"](t + 0.2))
        self.assertFalse(fw["xmas_skip_mode_check"](t + fw["XMAS_MODE_CHECK_INTERVAL"]))


if __name__ == "__main__":
    unittest.main()
