from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from emulator.server import (
    CODE_PATH,
    PROJECT_ROOT,
    STATIC_FILES,
    ConfigError,
    EmulatorHTTPServer,
    ScreenError,
    build_display_config,
    describe_screens,
    dim_color,
    extract_source_config,
    load_static_files,
    parse_bdf,
    render_screen_frame,
    source_revision,
)
from emulator.shims import (
    BDFFont,
    Bitmap,
    Group,
    Palette,
    TileGrid,
    draw_line,
    draw_progress_bar,
    draw_text,
    flatten_to_rgb,
    measure_text,
)


class SourceConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = CODE_PATH.read_text(encoding="utf-8")

    def test_extracts_matrix_and_btc_mode_layers(self) -> None:
        _, width, height, layers = extract_source_config(self.source)
        by_role = {layer["role"]: layer for layer in layers}

        self.assertEqual((width, height), (64, 32))
        self.assertEqual(
            set(by_role),
            {
                "price",
                "blockheight",
                "moscow",
                "status_pixel",
                "ticker",
                "time",
            },
        )
        self.assertEqual(by_role["price"]["position"], [2, -6])
        self.assertEqual(by_role["price"]["font"], "/fonts/Arial-Bold-12.bdf")
        self.assertEqual(by_role["price"]["color"], 0xFF4500)
        self.assertEqual(by_role["status_pixel"]["position"], [60, -2])
        self.assertEqual(by_role["status_pixel"]["font"], "/fonts/4x6-lean.bdf")
        self.assertEqual(by_role["ticker"]["position"], [0, 18])
        self.assertTrue(by_role["ticker"]["scrolling"])

    def test_reads_matrix_dimensions_from_constructor(self) -> None:
        changed = self.source.replace("width=64,", "width=80,", 1)

        _, width, height, _ = extract_source_config(changed)

        self.assertEqual((width, height), (80, 32))

    def test_allows_experimental_code_without_all_btc_layers(self) -> None:
        minimal = "GLOBAL_DIM_LEVEL = 6\n"
        values, width, height, layers = extract_source_config(minimal)
        self.assertEqual((width, height), (64, 32))
        self.assertEqual(values["GLOBAL_DIM_LEVEL"], 6)
        self.assertEqual(layers, [])

        with self.assertRaisesRegex(ConfigError, "missing BTC display layers"):
            extract_source_config(minimal, require_btc_layers=True)

    def test_preserves_tuples_for_tuple_keyed_dicts_and_normalizes_positions(self) -> None:
        source = (
            "GLOBAL_DIM_LEVEL = 8\n"
            "PRICE_TEXT_INDEX = 0\n"
            "ARTWORK = {(0, 0): 0xFF0000, (1, 2): 0x00FF00}\n"
            "NESTED = {('top', (3, 4)): 0xFFFFFF}\n"
            "matrixportal.add_text(\n"
            "    text_position=(2, -6),\n"
            "    text_font='/fonts/5x8-lean.bdf',\n"
            "    text_color=0xFF4500,\n"
            ")\n"
        )
        values, width, height, layers = extract_source_config(source)
        self.assertEqual((width, height), (64, 32))
        self.assertEqual(values["ARTWORK"], {(0, 0): 0xFF0000, (1, 2): 0x00FF00})
        self.assertEqual(values["NESTED"], {("top", (3, 4)): 0xFFFFFF})
        self.assertEqual(len(layers), 1)
        self.assertIsInstance(layers[0]["position"], list)
        self.assertEqual(layers[0]["position"], [2, -6])

        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            fonts_root = project_root / "Source" / "fonts"
            fonts_root.mkdir(parents=True)
            (project_root / "Source" / "code.py").write_text(source, encoding="utf-8")
            sample_bdf = (CODE_PATH.parent / "fonts" / "5x8-lean.bdf").read_text(encoding="latin-1")
            (fonts_root / "5x8-lean.bdf").write_text(sample_bdf, encoding="latin-1")
            config = build_display_config(project_root)
            serialized = json.dumps(config)
            self.assertIn('"position": [2, -6]', serialized)

    def test_reports_syntax_errors_without_importing_firmware(self) -> None:
        with self.assertRaisesRegex(ConfigError, "Source/code.py:1"):
            extract_source_config("this is not valid Python:")

    def test_dim_color_matches_firmware_integer_scaling(self) -> None:
        self.assertEqual(dim_color(0xFF4500, 10), 0xFF4500)
        self.assertEqual(dim_color(0xFF4500, 5), 0x7F2200)
        self.assertEqual(dim_color(0x000001, 1), 0x000001)


class FontTests(unittest.TestCase):
    def test_parses_ascii_glyph_metrics_and_pixels(self) -> None:
        font = parse_bdf(CODE_PATH.parent / "fonts" / "Arial-Bold-12.bdf")
        glyph = font["glyphs"][str(ord("C"))]

        self.assertEqual(font["ascent"], 15)
        self.assertEqual(glyph["width"], 10)
        self.assertEqual(glyph["height"], 12)
        self.assertEqual(glyph["shiftX"], 12)
        self.assertEqual(glyph["rows"][0], "0001111100")


class DisplayShimTests(unittest.TestCase):
    def test_bitmap_palette_group_compositing_with_transparency(self) -> None:
        bg = Bitmap(4, 2, 4)
        bg.fill(1)
        bg_pal = Palette(4)
        bg_pal[1] = 0x102030

        fg = Bitmap(2, 2, 4)
        fg[0, 0] = 0
        fg[1, 1] = 1
        fg_pal = Palette(4)
        fg_pal.make_transparent(0)
        fg_pal[1] = 0xFF7A00

        root = Group()
        root.append(TileGrid(bg, pixel_shader=bg_pal))
        root.append(TileGrid(fg, pixel_shader=fg_pal, x=1, y=0))

        rgb = flatten_to_rgb(root, width=4, height=2)
        self.assertEqual(len(rgb), 8)
        self.assertEqual(rgb[0], 0x102030)
        self.assertEqual(rgb[1], 0x102030)  # transparent index 0 preserves background
        self.assertEqual(rgb[6], 0xFF7A00)  # fg(1,1) at offset x=1 -> (2,1)

    def test_text_line_and_progress_bar_helpers(self) -> None:
        font = BDFFont(parse_bdf(CODE_PATH.parent / "fonts" / "4x6-lean.bdf"))
        bmp = Bitmap(64, 32, 8)
        pal = Palette(8)
        pal[1] = 0xFFFFFF
        pal[2] = 0xFF7A00
        pal[3] = 0x666666

        tight_w, _ = measure_text(font, "66.0%", tight=True)
        normal_w, _ = measure_text(font, "66.0%", tight=False)
        self.assertLess(tight_w, normal_w)

        drawn_w = draw_text(bmp, font, "~495D", 2, 1, 1, tight=True)
        self.assertGreater(drawn_w, 0)
        draw_line(bmp, 2, 10, 20, 10, 2)
        draw_progress_bar(bmp, 2, 18, 60, 6, 0.25, 2, 3, show_ticks=False)
        self.assertEqual(bmp[45, 19], 0)

        draw_progress_bar(bmp, 2, 18, 60, 6, 0.25, 2, 3, show_ticks=True)
        rgb = flatten_to_rgb(bmp, pal)
        self.assertEqual(len(rgb), 64 * 32)
        self.assertIn(0xFFFFFF, rgb)
        self.assertIn(0xFF7A00, rgb)

    def test_draw_text_renders_4x6_plus_as_square(self) -> None:
        font = BDFFont(parse_bdf(CODE_PATH.parent / "fonts" / "4x6-lean.bdf"))
        bmp = Bitmap(64, 32, 4)
        draw_text(bmp, font, "+-", 4, 10, 1, tight=True)
        plus_coords = {
            (x - 4, y - 10)
            for y in range(10, 15)
            for x in range(4, 7)
            if bmp[x, y] == 1
        }
        minus_rows = {
            y - 10
            for y in range(10, 15)
            for x in range(8, 11)
            if bmp[x, y] == 1
        }
        self.assertEqual(plus_coords, {(1, 1), (0, 2), (1, 2), (2, 2), (1, 3)})
        self.assertEqual(minus_rows, {2})


class DisplayConfigTests(unittest.TestCase):
    def test_builds_browser_config_without_secrets(self) -> None:
        config = build_display_config()
        serialized = json.dumps(config).lower()

        self.assertEqual(config["display"], {"width": 64, "height": 32})
        self.assertEqual(config["source"]["mode"], "btc")
        self.assertTrue(config["btc"]["available"])
        self.assertEqual(len(config["btc"]["layers"]), 6)
        self.assertEqual(len(config["fonts"]), 3)
        self.assertGreaterEqual(len(config["screens"]), 1)
        self.assertNotIn("password", serialized)
        self.assertNotIn("wifi_ssid", serialized)
        self.assertNotIn("proxy_base", serialized)
        self.assertNotIn("device_keys", serialized)

    def test_discovers_all_fonts_even_without_btc_layers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            fonts_root = project_root / "Source" / "fonts"
            fonts_root.mkdir(parents=True)
            (project_root / "Source" / "code.py").write_text("GLOBAL_DIM_LEVEL = 7\n", encoding="utf-8")
            sample_bdf = (CODE_PATH.parent / "fonts" / "4x6-lean.bdf").read_text(encoding="latin-1")
            (fonts_root / "4x6-lean.bdf").write_text(sample_bdf, encoding="latin-1")

            config = build_display_config(project_root)
            self.assertFalse(config["btc"]["available"])
            self.assertIn("/fonts/4x6-lean.bdf", config["fonts"])

    def test_revision_tracks_source_fonts_and_concept_screens(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project_root = Path(temp_dir)
            source_root = project_root / "Source"
            fonts_root = source_root / "fonts"
            screens_root = project_root / "emulator" / "screens"
            fonts_root.mkdir(parents=True)
            screens_root.mkdir(parents=True)
            code_path = source_root / "code.py"
            font_path = fonts_root / "display.bdf"
            screen_path = screens_root / "concept.py"
            code_path.write_text("VALUE = 1\n", encoding="utf-8")
            font_path.write_text("FONT A\n", encoding="utf-8")
            screen_path.write_text("def render(b, p, f, a): pass\n", encoding="utf-8")
            initial = source_revision(project_root)

            code_path.write_text("VALUE = 2\n", encoding="utf-8")
            code_change = source_revision(project_root)
            code_path.write_text("VALUE = 1\n", encoding="utf-8")
            font_path.write_text("FONT B\n", encoding="utf-8")
            font_change = source_revision(project_root)
            font_path.write_text("FONT A\n", encoding="utf-8")
            screen_path.write_text("def render(b, p, f, a): b.fill(0)\n", encoding="utf-8")
            screen_change = source_revision(project_root)

        self.assertNotEqual(initial, code_change)
        self.assertNotEqual(initial, font_change)
        self.assertNotEqual(initial, screen_change)


class ConceptScreenTests(unittest.TestCase):
    def test_renders_builtin_example_concept_screen(self) -> None:
        screens = describe_screens()
        ids = {s["id"]: s for s in screens}
        self.assertIn("example_concept", ids)
        self.assertIsNone(ids["example_concept"]["error"])
        self.assertIn("Alert", ids["example_concept"]["presets"])

        frame = render_screen_frame("example_concept", {"accent": "green", "progress": 100})
        self.assertEqual((frame["width"], frame["height"]), (64, 32))
        self.assertEqual(len(frame["pixels"]), 64 * 32)
        self.assertIn(0x00E676, frame["pixels"])

    def test_loads_extra_screen_returning_group_and_handles_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            good = Path(temp_dir) / "custom_card.py"
            good.write_text(
                "from emulator.shims import Bitmap, Group, Palette, TileGrid\n"
                "TITLE = 'Custom Card'\n"
                "PARAMS = [{'name': 'color', 'type': 'number', 'default': 0x123456}]\n"
                "def render(bitmap, palette, fonts, params):\n"
                "    b = Bitmap(64, 32, 2)\n"
                "    p = Palette(2)\n"
                "    p[1] = int(params['color'])\n"
                "    b[3, 4] = 1\n"
                "    g = Group()\n"
                "    g.append(TileGrid(b, pixel_shader=p))\n"
                "    return g\n",
                encoding="utf-8",
            )
            broken = Path(temp_dir) / "broken_card.py"
            broken.write_text("def render(b, p, f, a):\n    raise ValueError('boom')\n", encoding="utf-8")

            frame = render_screen_frame("custom_card", {"color": 0x00FF88}, extra_screens=[good])
            self.assertEqual(frame["pixels"][4 * 64 + 3], 0x00FF88)

            with self.assertRaisesRegex(ScreenError, "ValueError: boom"):
                render_screen_frame("broken_card", {}, extra_screens=[broken])

    def test_http_api_serves_config_and_rendered_frames(self) -> None:
        server = EmulatorHTTPServer(("127.0.0.1", 0), project_root=PROJECT_ROOT)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{port}/api/config") as resp:
                config = json.loads(resp.read().decode("utf-8"))
            self.assertIn("screens", config)

            req = Request(
                f"http://127.0.0.1:{port}/api/frame",
                data=json.dumps({"screen": "example_concept", "params": {"accent": "cyan"}}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req) as resp:
                frame = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(len(frame["pixels"]), 64 * 32)
            self.assertIn(0x38B6FF, frame["pixels"])

            bad_req = Request(
                f"http://127.0.0.1:{port}/api/frame",
                data=json.dumps({"screen": "does_not_exist"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as ctx:
                urlopen(bad_req)
            self.assertEqual(ctx.exception.code, 422)
        finally:
            server.shutdown()
            server.server_close()


class StaticAssetTests(unittest.TestCase):
    def test_preloads_assets_before_the_watched_checkout_changes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            web_root = Path(temp_dir)
            for filename in set(STATIC_FILES.values()):
                (web_root / filename).write_bytes(filename.encode("ascii"))

            assets = load_static_files(web_root)
            for path in web_root.iterdir():
                path.unlink()

        self.assertEqual(assets["index.html"][0], b"index.html")
        self.assertEqual(assets["styles.css"][1], "text/css")
        self.assertEqual(assets["blocktron-logo.svg"][1], "image/svg+xml")

    def test_reports_a_missing_static_asset_at_startup(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(ConfigError, "Unable to load emulator asset"):
                load_static_files(Path(temp_dir))


class TasksConfigTests(unittest.TestCase):
    def test_vscode_tasks_preserve_macos_and_windows_deploy(self) -> None:
        tasks_path = PROJECT_ROOT / ".vscode" / "tasks.json"
        data = json.loads(tasks_path.read_text(encoding="utf-8"))
        by_label = {task["label"]: task for task in data["tasks"]}
        deploy = by_label["Deploy to CircuitPython Device"]
        self.assertIn("CIRCUITPY", deploy["osx"]["command"])
        self.assertIn("Copy-Item", deploy["windows"]["command"])
        self.assertIn("Preview LED Display", by_label)


if __name__ == "__main__":
    unittest.main()
