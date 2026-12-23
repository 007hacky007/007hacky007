import dataclasses
import unittest
from pathlib import Path

from tools import render
from tools.build import BUDGET, jobs, over_budget, tile_overflows
from tools.model import load_profile
from tools.pages import TILE_SIZE, tile_html

ROOT = Path(__file__).resolve().parent.parent
PROFILE = load_profile(ROOT / "projects.toml")


class BuildTest(unittest.TestCase):
    def test_jobs_cover_every_image(self):
        js = jobs(PROFILE, ROOT)
        paths = [j.out for j in js]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(sum(1 for j in js if j.kind == "banner"), 4)
        # every project has a tile, also the one shown in its category's banner
        self.assertEqual(sum(1 for j in js if j.kind == "tile"), 2 * len(PROFILE.projects))
        self.assertIn("images/tile-street-rod-dark.png", paths)
        self.assertIn("images/banner-street-rod.webp", paths)
        self.assertIn("images/tile-mail-mcp-light.png", paths)
        self.assertEqual({(j.width, j.height) for j in js if j.kind == "banner"}, {(900, 260)})
        self.assertEqual({(j.width, j.height) for j in js if j.kind == "tile"}, {(120, 128)})

    def test_budget(self):
        self.assertEqual(BUDGET, {"banner": 300 * 1024, "tile": 30 * 1024})
        self.assertEqual(over_budget([("a.webp", "banner", 300 * 1024)]), [])
        self.assertEqual(over_budget([("a.webp", "banner", 300 * 1024 + 1)]), ["a.webp"])
        self.assertEqual(over_budget([("t.png", "tile", 31 * 1024)]), ["t.png"])



@unittest.skipUnless(Path(render.CHROME).exists(), "Chrome not installed")
class CaptionFitTest(unittest.TestCase):
    def tile(self, name):
        p = dataclasses.replace(PROFILE.others("apps")[0], name=name)
        return render.screenshot(tile_html(p, "dark", ROOT), *TILE_SIZE)

    def test_normal_names_fit(self):
        for name in ["Sleep on Low Battery", "Kdo chce bít milionáře", "NFS Underground 2"]:
            with self.subTest(name=name):
                self.assertFalse(tile_overflows(self.tile(name)))

    def test_long_single_word_is_caught(self):
        self.assertTrue(tile_overflows(self.tile("PhotoCatalogManagerStudioXYZ")))

    def test_three_lines_is_caught(self):
        self.assertTrue(tile_overflows(self.tile("WWW MMMMMMM WWWWW MMMMMM")))


if __name__ == "__main__":
    unittest.main()
