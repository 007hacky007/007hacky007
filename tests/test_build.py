import unittest
from pathlib import Path

from tools.build import BUDGET, jobs, over_budget
from tools.model import load_profile

ROOT = Path(__file__).resolve().parent.parent
PROFILE = load_profile(ROOT / "projects.toml")


class BuildTest(unittest.TestCase):
    def test_jobs_cover_every_image(self):
        js = jobs(PROFILE, ROOT)
        paths = [j.out for j in js]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(sum(1 for j in js if j.kind == "banner"), 4)
        self.assertEqual(sum(1 for j in js if j.kind == "tile"), 36)
        self.assertIn("images/banner-street-rod.webp", paths)
        self.assertIn("images/tile-mail-mcp-light.png", paths)
        self.assertEqual({(j.width, j.height) for j in js if j.kind == "banner"}, {(900, 260)})
        self.assertEqual({(j.width, j.height) for j in js if j.kind == "tile"}, {(120, 128)})

    def test_budget(self):
        self.assertEqual(BUDGET, {"banner": 300 * 1024, "tile": 30 * 1024})
        self.assertEqual(over_budget([("a.webp", "banner", 300 * 1024)]), [])
        self.assertEqual(over_budget([("a.webp", "banner", 300 * 1024 + 1)]), ["a.webp"])
        self.assertEqual(over_budget([("t.png", "tile", 31 * 1024)]), ["t.png"])


if __name__ == "__main__":
    unittest.main()
