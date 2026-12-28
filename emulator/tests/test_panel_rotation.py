import ast
import unittest
from pathlib import Path


CODE_PATH = Path(__file__).resolve().parents[2] / "Source" / "code.py"
TREE = ast.parse(CODE_PATH.read_text(encoding="utf-8"), filename=str(CODE_PATH))


def load_get_display_rotation():
    nodes = [
        node for node in TREE.body
        if isinstance(node, ast.FunctionDef) and node.name == "get_display_rotation"
    ]
    namespace = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(CODE_PATH), "exec"), namespace)
    return namespace["get_display_rotation"]


class PanelRotationTests(unittest.TestCase):
    def test_only_180_flips_the_display(self):
        rotation = load_get_display_rotation()
        for setting in (180, "180", " 180 "):
            self.assertEqual(rotation(setting), 180, repr(setting))
        # 90 and 270 would swap the 64x32 layout, so they are ignored too
        for setting in (None, "", "abc", 0, "0", 90, 270, -180, 360):
            self.assertEqual(rotation(setting), 0, repr(setting))


if __name__ == "__main__":
    unittest.main()
