#!/usr/bin/env python3
"""Serve a local, dev-only preview workbench for the BlockTron LED display."""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import mimetypes
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from emulator.shims import BDFFont, Bitmap, Group, Palette, TileGrid, dim_color, flatten_to_rgb


SOURCE_ROOT = PROJECT_ROOT / "Source"
CODE_PATH = SOURCE_ROOT / "code.py"
WEB_ROOT = PROJECT_ROOT / "emulator" / "web"
BUILTIN_SCREENS_ROOT = PROJECT_ROOT / "emulator" / "screens"

STATIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/blocktron-logo.svg": "blocktron-logo.svg",
    "/styles.css": "styles.css",
}

ASCII_CODEPOINTS = frozenset(range(32, 127)) | {0}
REQUIRED_BTC_LAYERS = {
    "price",
    "blockheight",
    "moscow",
    "status_pixel",
    "ticker",
    "time",
}


class ConfigError(RuntimeError):
    """Raised when display configuration cannot be read from the source."""


class ScreenError(RuntimeError):
    """Raised when a custom screen concept fails to load or render."""


def load_static_files(
    web_root: Path = WEB_ROOT,
) -> dict[str, tuple[bytes, str]]:
    """Load the browser UI once so it survives checkout branch changes."""
    assets = {}
    for filename in sorted(set(STATIC_FILES.values())):
        path = web_root / filename
        try:
            content = path.read_bytes()
        except OSError as exc:
            raise ConfigError(f"Unable to load emulator asset {path}: {exc}") from exc
        content_type, _ = mimetypes.guess_type(path.name)
        assets[filename] = (content, content_type or "application/octet-stream")
    return assets


def _evaluate_node(node: ast.AST, values: dict[str, Any]) -> Any:
    """Evaluate the small literal subset used by display configuration."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in values:
            raise ValueError(f"unknown name: {node.id}")
        return values[node.id]
    if isinstance(node, ast.Tuple):
        return tuple(_evaluate_node(item, values) for item in node.elts)
    if isinstance(node, (ast.List, ast.Set)):
        return [_evaluate_node(item, values) for item in node.elts]
    if isinstance(node, ast.Dict):
        result = {}
        for key, value in zip(node.keys, node.values):
            if key is None:
                raise ValueError("unsupported dict unpacking")
            result[_evaluate_node(key, values)] = _evaluate_node(value, values)
        return result
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_evaluate_node(node.operand, values)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "dim_color"
        and len(node.args) == 2
    ):
        return dim_color(
            int(_evaluate_node(node.args[0], values)),
            int(_evaluate_node(node.args[1], values)),
        )
    raise ValueError(f"unsupported expression: {type(node).__name__}")


def _text_role_names(values: dict[str, Any]) -> dict[int, str]:
    roles = {}
    for name, value in values.items():
        if name.endswith("_TEXT_INDEX") and isinstance(value, int):
            roles[value] = name.removesuffix("_TEXT_INDEX").lower()
        elif name == "STATUS_PIXEL_INDEX" and isinstance(value, int):
            roles[value] = "status_pixel"
    return roles


def _raw_text_color(node: ast.AST, values: dict[str, Any]) -> int:
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "dim_color"
        and node.args
    ):
        return int(_evaluate_node(node.args[0], values))
    return int(_evaluate_node(node, values))


def _extract_text_layers(
    tree: ast.Module,
    values: dict[str, Any],
) -> list[dict[str, Any]]:
    roles = _text_role_names(values)
    layers = []

    for statement in tree.body:
        if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
            continue
        call = statement.value
        if not (
            isinstance(call.func, ast.Attribute)
            and call.func.attr == "add_text"
            and isinstance(call.func.value, ast.Name)
            and call.func.value.id == "matrixportal"
        ):
            continue

        keywords = {keyword.arg: keyword.value for keyword in call.keywords if keyword.arg}
        index = len(layers)
        try:
            raw_position = _evaluate_node(keywords["text_position"], values)
            if not isinstance(raw_position, (list, tuple)) or len(raw_position) != 2:
                raise TypeError("text_position must be a 2-element sequence")
            position = [int(raw_position[0]), int(raw_position[1])]
            font = str(_evaluate_node(keywords["text_font"], values))
            color = _raw_text_color(keywords["text_color"], values)
        except (KeyError, ValueError, TypeError):
            position = [0, 0]
            font = "/fonts/5x8-lean.bdf"
            color = 0xFFFFFF

        try:
            text = str(_evaluate_node(keywords["text"], values))
        except (KeyError, ValueError, TypeError):
            text = ""

        try:
            scale = int(_evaluate_node(keywords["text_scale"], values))
        except (KeyError, ValueError, TypeError):
            scale = 1

        try:
            scrolling = bool(_evaluate_node(keywords["scrolling"], values))
        except (KeyError, ValueError, TypeError):
            scrolling = False

        layers.append(
            {
                "index": index,
                "role": roles.get(index, f"text_{index}"),
                "position": position,
                "font": font,
                "color": color,
                "scale": scale,
                "scrolling": scrolling,
                "initialText": text,
            }
        )

    return layers


def extract_source_config(
    source: str,
    source_path: Path = CODE_PATH,
    *,
    require_btc_layers: bool = False,
) -> tuple[dict[str, Any], int, int, list[dict[str, Any]]]:
    """Extract display-only constants without importing hardware-bound code.py."""
    try:
        tree = ast.parse(source, filename=str(source_path))
    except SyntaxError as exc:
        raise ConfigError(
            f"{source_path}:{exc.lineno}: {exc.msg}"
        ) from exc

    values: dict[str, Any] = {}
    display_width = 64
    display_height = 32

    for statement in tree.body:
        if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
            continue

        if isinstance(statement, ast.Assign):
            if len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
                continue
            name = statement.targets[0].id
            value_node = statement.value
        else:
            if not isinstance(statement.target, ast.Name) or statement.value is None:
                continue
            name = statement.target.id
            value_node = statement.value

        if (
            name == "matrixportal"
            and isinstance(value_node, ast.Call)
            and isinstance(value_node.func, ast.Name)
            and value_node.func.id == "MatrixPortal"
        ):
            for keyword in value_node.keywords:
                if keyword.arg == "width":
                    display_width = int(_evaluate_node(keyword.value, values))
                elif keyword.arg == "height":
                    display_height = int(_evaluate_node(keyword.value, values))
            continue

        try:
            values[name] = _evaluate_node(value_node, values)
        except (ValueError, TypeError):
            continue

    layers = _extract_text_layers(tree, values)
    if require_btc_layers:
        roles = {layer["role"] for layer in layers}
        missing = sorted(REQUIRED_BTC_LAYERS - roles)
        if missing:
            raise ConfigError(
                "Source/code.py is missing BTC display layers: " + ", ".join(missing)
            )

    return values, display_width, display_height, layers


def parse_bdf(path: Path, codepoints: frozenset[int] = ASCII_CODEPOINTS) -> dict[str, Any]:
    """Parse BDF glyphs into JSON-safe pixel rows and metrics."""
    try:
        lines = path.read_text(encoding="latin-1").splitlines()
    except OSError as exc:
        raise ConfigError(f"Unable to read font {path}: {exc}") from exc

    ascent = 0
    descent = 0
    bounding_box = [0, 0, 0, 0]
    glyphs: dict[str, Any] = {}
    current: dict[str, Any] | None = None
    reading_bitmap = False

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("FONTBOUNDINGBOX "):
            bounding_box = [int(part) for part in line.split()[1:5]]
        elif line.startswith("FONT_ASCENT "):
            ascent = int(line.split()[1])
        elif line.startswith("FONT_DESCENT "):
            descent = int(line.split()[1])
        elif line.startswith("STARTCHAR"):
            current = {
                "codepoint": None,
                "shiftX": 0,
                "width": 0,
                "height": 0,
                "dx": 0,
                "dy": 0,
                "rows": [],
            }
            reading_bitmap = False
        elif current is not None and line.startswith("ENCODING "):
            current["codepoint"] = int(line.split()[1])
        elif current is not None and line.startswith("DWIDTH "):
            current["shiftX"] = int(line.split()[1])
        elif current is not None and line.startswith("BBX "):
            width, height, dx, dy = (int(part) for part in line.split()[1:5])
            current["width"] = width
            current["height"] = height
            current["dx"] = dx
            current["dy"] = dy
        elif current is not None and line == "BITMAP":
            reading_bitmap = True
        elif current is not None and line == "ENDCHAR":
            codepoint = current["codepoint"]
            if codepoint in codepoints:
                glyphs[str(codepoint)] = {
                    "width": current["width"],
                    "height": current["height"],
                    "dx": current["dx"],
                    "dy": current["dy"],
                    "shiftX": current["shiftX"],
                    "rows": current["rows"],
                }
            current = None
            reading_bitmap = False
        elif current is not None and reading_bitmap:
            width = current["width"]
            hex_bits = len(line) * 4
            encoded = int(line, 16)
            bits = format(encoded, f"0{hex_bits}b")[:width]
            current["rows"].append(bits)

    return {
        "ascent": ascent,
        "descent": descent,
        "boundingBox": bounding_box,
        "glyphs": glyphs,
    }


def _safe_font_path(source_root: Path, font_name: str) -> Path:
    relative = font_name.lstrip("/")
    candidate = (source_root / relative).resolve()
    try:
        candidate.relative_to(source_root.resolve())
    except ValueError as exc:
        raise ConfigError(f"Font path escapes Source: {font_name}") from exc
    return candidate


def _discover_font_files(source_root: Path, referenced: set[str]) -> dict[str, Path]:
    font_map: dict[str, Path] = {}
    fonts_dir = source_root / "fonts"
    if fonts_dir.is_dir():
        for bdf_path in sorted(fonts_dir.glob("*.bdf")):
            font_map[f"/fonts/{bdf_path.name}"] = bdf_path
    for font_name in sorted(referenced):
        font_map[font_name] = _safe_font_path(source_root, font_name)
    return font_map


def discover_screen_files(
    project_root: Path = PROJECT_ROOT,
    extra_screens: list[Path] | tuple[Path, ...] = (),
) -> dict[str, Path]:
    """Discover standalone dev screen concept scripts without executing them."""
    discovered: dict[str, Path] = {}
    search_dirs: list[Path] = []
    project_screens = (project_root / "emulator" / "screens").resolve()
    if project_screens.is_dir():
        search_dirs.append(project_screens)
    builtin_screens = BUILTIN_SCREENS_ROOT.resolve()
    if builtin_screens.is_dir() and builtin_screens != project_screens:
        search_dirs.append(builtin_screens)

    for directory in search_dirs:
        for script_path in sorted(directory.glob("*.py")):
            if script_path.name.startswith("_"):
                continue
            screen_id = script_path.stem
            if screen_id not in discovered:
                discovered[screen_id] = script_path

    for raw_path in extra_screens:
        resolved = Path(raw_path).expanduser().resolve()
        if not resolved.is_file():
            raise ConfigError(f"Screen script not found: {resolved}")
        screen_id = resolved.stem
        counter = 2
        while screen_id in discovered and discovered[screen_id] != resolved:
            screen_id = f"{resolved.stem}_{counter}"
            counter += 1
        discovered[screen_id] = resolved

    return discovered


def _load_screen_module(screen_id: str, path: Path) -> Any:
    module_name = f"blocktron_emulator_screen_{screen_id}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ScreenError(f"Unable to load screen script: {path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise ScreenError(f"{path.name}: {type(exc).__name__}: {exc}") from exc
    if not callable(getattr(module, "render", None)):
        raise ScreenError(f"{path.name} must define a render(bitmap, palette, fonts, params) function")
    return module


def _normalize_params_schema(raw_params: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_params, (list, tuple)):
        return []
    normalized: list[dict[str, Any]] = []
    for item in raw_params:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        param_type = str(item.get("type", "text"))
        if param_type not in ("text", "number", "boolean", "select"):
            param_type = "text"
        entry: dict[str, Any] = {
            "name": str(item["name"]),
            "label": str(item.get("label", item["name"])),
            "type": param_type,
            "default": item.get("default", False if param_type == "boolean" else ""),
        }
        for key in ("min", "max", "step", "maxLength", "options"):
            if key in item:
                entry[key] = item[key]
        normalized.append(entry)
    return normalized


def _normalize_presets(raw_presets: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(raw_presets, dict):
        return {}
    return {
        str(name): dict(values)
        for name, values in raw_presets.items()
        if isinstance(values, dict)
    }


def _display_path(path: Path, project_root: Path) -> str:
    try:
        return str(path.resolve().relative_to(project_root.resolve()))
    except ValueError:
        try:
            return str(path.resolve().relative_to(PROJECT_ROOT.resolve()))
        except ValueError:
            return path.name


def describe_screens(
    project_root: Path = PROJECT_ROOT,
    extra_screens: list[Path] | tuple[Path, ...] = (),
) -> list[dict[str, Any]]:
    """Return metadata for all discovered standalone concept screens."""
    screens = []
    for screen_id, path in discover_screen_files(project_root, extra_screens).items():
        source_label = _display_path(path, project_root)
        try:
            module = _load_screen_module(screen_id, path)
            screens.append(
                {
                    "id": screen_id,
                    "title": str(getattr(module, "TITLE", screen_id.replace("_", " ").title())),
                    "description": str(getattr(module, "DESCRIPTION", "")),
                    "source": source_label,
                    "params": _normalize_params_schema(getattr(module, "PARAMS", [])),
                    "presets": _normalize_presets(getattr(module, "PRESETS", {})),
                    "error": None,
                }
            )
        except ScreenError as exc:
            screens.append(
                {
                    "id": screen_id,
                    "title": screen_id.replace("_", " ").title(),
                    "description": "",
                    "source": source_label,
                    "params": [],
                    "presets": {},
                    "error": str(exc),
                }
            )
    return screens


def render_screen_frame(
    screen_id: str,
    params: dict[str, Any] | None = None,
    *,
    project_root: Path = PROJECT_ROOT,
    extra_screens: list[Path] | tuple[Path, ...] = (),
    width: int = 64,
    height: int = 32,
) -> dict[str, Any]:
    """Execute a standalone dev screen script and return its 64x32 RGB framebuffer."""
    screen_files = discover_screen_files(project_root, extra_screens)
    path = screen_files.get(screen_id)
    if path is None:
        raise ScreenError(f"Unknown screen: {screen_id}")

    module = _load_screen_module(screen_id, path)
    source_root = project_root / "Source"
    font_files = _discover_font_files(source_root, set())
    fonts = {
        font_name: BDFFont(parse_bdf(font_path))
        for font_name, font_path in font_files.items()
    }

    schema = _normalize_params_schema(getattr(module, "PARAMS", []))
    merged_params = {item["name"]: item["default"] for item in schema}
    if isinstance(params, dict):
        merged_params.update(params)

    bitmap = Bitmap(width, height, 256)
    palette = Palette(16)
    try:
        result = module.render(bitmap, palette, fonts, merged_params)
    except Exception as exc:
        raise ScreenError(f"{path.name}: {type(exc).__name__}: {exc}") from exc

    if isinstance(result, (TileGrid, Group)):
        pixels = flatten_to_rgb(result, width=width, height=height)
    else:
        pixels = flatten_to_rgb(bitmap, palette, width=width, height=height)

    return {
        "screen": screen_id,
        "width": width,
        "height": height,
        "pixels": pixels,
        "revision": source_revision(project_root, extra_screens),
    }


def watched_files(
    project_root: Path = PROJECT_ROOT,
    extra_screens: list[Path] | tuple[Path, ...] = (),
) -> list[Path]:
    source_root = project_root / "Source"
    files = [source_root / "code.py"]
    files.extend(sorted((source_root / "fonts").glob("*.bdf")))
    seen = {p.resolve() for p in files if p.exists()}
    for screen_path in discover_screen_files(project_root, extra_screens).values():
        resolved = screen_path.resolve()
        if resolved not in seen:
            files.append(screen_path)
            seen.add(resolved)
    return files


def source_revision(
    project_root: Path = PROJECT_ROOT,
    extra_screens: list[Path] | tuple[Path, ...] = (),
) -> str:
    digest = hashlib.sha256()
    for path in watched_files(project_root, extra_screens):
        digest.update(_display_path(path, project_root).encode("utf-8"))
        try:
            digest.update(path.read_bytes())
        except OSError:
            digest.update(b"<missing>")
    return digest.hexdigest()[:12]


def build_display_config(
    project_root: Path = PROJECT_ROOT,
    extra_screens: list[Path] | tuple[Path, ...] = (),
) -> dict[str, Any]:
    source_root = project_root / "Source"
    code_path = source_root / "code.py"
    try:
        source = code_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"Unable to read {code_path}: {exc}") from exc

    values, width, height, layers = extract_source_config(source, code_path)
    roles = {layer["role"] for layer in layers}
    missing_btc = sorted(REQUIRED_BTC_LAYERS - roles)
    font_files = _discover_font_files(source_root, {layer["font"] for layer in layers})
    fonts = {
        font_name: parse_bdf(font_path)
        for font_name, font_path in font_files.items()
    }

    return {
        "revision": source_revision(project_root, extra_screens),
        "display": {"width": width, "height": height},
        "source": {
            "path": "Source/code.py",
            "mode": "btc",
        },
        "brightness": values.get("GLOBAL_DIM_LEVEL", 10),
        "btc": {
            "available": len(missing_btc) == 0,
            "missingLayers": missing_btc,
            "layers": {layer["role"]: layer for layer in layers},
        },
        "screens": describe_screens(project_root, extra_screens),
        "fonts": fonts,
    }


class EmulatorHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        project_root: Path,
        web_root: Path = WEB_ROOT,
        extra_screens: list[Path] | tuple[Path, ...] = (),
        verbose: bool = False,
    ) -> None:
        self.project_root = project_root.resolve()
        self.extra_screens = tuple(Path(p).expanduser().resolve() for p in extra_screens)
        self.static_files = load_static_files(web_root)
        self.verbose = verbose
        super().__init__(server_address, EmulatorRequestHandler)


class EmulatorRequestHandler(BaseHTTPRequestHandler):
    server: EmulatorHTTPServer

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/config":
            self._serve_config()
            return
        if path == "/api/revision":
            self._send_json(
                {"revision": source_revision(self.server.project_root, self.server.extra_screens)},
                cache_control="no-store",
            )
            return
        if path == "/api/frame":
            query = parse_qs(parsed.query)
            screen_id = (query.get("screen") or [""])[0]
            self._serve_frame(screen_id, {})
            return
        if path == "/api/health":
            self._send_json({"status": "ok"}, cache_control="no-store")
            return
        if path in STATIC_FILES:
            self._serve_static(STATIC_FILES[path])
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        path = urlparse(self.path).path
        if path != "/api/frame":
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(length, 65536)) if length > 0 else b"{}"
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            self._send_json(
                {"error": f"Invalid JSON request: {exc}"},
                status=HTTPStatus.BAD_REQUEST,
                cache_control="no-store",
            )
            return
        if not isinstance(body, dict):
            self._send_json(
                {"error": "Request body must be a JSON object"},
                status=HTTPStatus.BAD_REQUEST,
                cache_control="no-store",
            )
            return
        screen_id = str(body.get("screen", ""))
        params = body.get("params") if isinstance(body.get("params"), dict) else {}
        self._serve_frame(screen_id, params)

    def _serve_config(self) -> None:
        try:
            config = build_display_config(self.server.project_root, self.server.extra_screens)
        except ConfigError as exc:
            self._send_json(
                {
                    "error": str(exc),
                    "revision": source_revision(self.server.project_root, self.server.extra_screens),
                },
                status=HTTPStatus.UNPROCESSABLE_ENTITY,
                cache_control="no-store",
            )
            return
        self._send_json(config, cache_control="no-store")

    def _serve_frame(self, screen_id: str, params: dict[str, Any]) -> None:
        if not screen_id:
            self._send_json(
                {"error": "Missing screen identifier"},
                status=HTTPStatus.BAD_REQUEST,
                cache_control="no-store",
            )
            return
        try:
            frame = render_screen_frame(
                screen_id,
                params,
                project_root=self.server.project_root,
                extra_screens=self.server.extra_screens,
            )
        except (ConfigError, ScreenError) as exc:
            self._send_json(
                {
                    "error": str(exc),
                    "revision": source_revision(self.server.project_root, self.server.extra_screens),
                },
                status=HTTPStatus.UNPROCESSABLE_ENTITY,
                cache_control="no-store",
            )
            return
        self._send_json(frame, cache_control="no-store")

    def _serve_static(self, filename: str) -> None:
        try:
            content, content_type = self.server.static_files[filename]
        except KeyError:
            self.send_error(HTTPStatus.NOT_FOUND, "Static file not found")
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'")
        self.end_headers()
        self.wfile.write(content)

    def _send_json(
        self,
        payload: Any,
        *,
        status: HTTPStatus = HTTPStatus.OK,
        cache_control: str = "no-cache",
    ) -> None:
        content = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", cache_control)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format_string: str, *args: Any) -> None:
        if self.server.verbose:
            super().log_message(format_string, *args)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Preview BlockTron 64x32 displays and custom screen concepts in a browser."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=PROJECT_ROOT,
        help="BlockTron checkout containing the Source directory to watch.",
    )
    parser.add_argument(
        "--screen",
        dest="screens",
        action="append",
        type=Path,
        default=[],
        help="Additional standalone concept screen script (.py) to load and watch.",
    )
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    project_root = args.project_root.expanduser().resolve()
    code_path = project_root / "Source" / "code.py"
    if not code_path.is_file():
        print(f"Unable to find firmware source: {code_path}", file=sys.stderr)
        return 1

    try:
        server = EmulatorHTTPServer(
            (args.host, args.port),
            project_root=project_root,
            extra_screens=args.screens,
            verbose=args.verbose,
        )
    except (ConfigError, OSError) as exc:
        print(f"Unable to start emulator: {exc}", file=sys.stderr)
        return 1

    host, port = server.server_address[:2]
    print(f"BlockTron emulator: http://{host}:{port}", flush=True)
    print(f"Watching {code_path}, {code_path.parent / 'fonts' / '*.bdf'}, and concept screens")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping emulator.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
