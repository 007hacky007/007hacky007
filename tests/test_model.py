import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.model import ConfigError, load_profile

FIX = Path(__file__).parent / "fixtures"


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for f in FIX.iterdir():
            shutil.copy(f, self.tmp / f.name)
        self.toml = self.tmp / "minimal.toml"
        self.text = self.toml.read_text(encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def load_with(self, old, new, count=1):
        self.assertIn(old, self.text)
        self.toml.write_text(self.text.replace(old, new, count), encoding="utf-8")
        return load_profile(self.toml)

    def assertConfigError(self, needle, old, new, count=1):
        with self.assertRaises(ConfigError) as cm:
            self.load_with(old, new, count)
        self.assertIn(needle, str(cm.exception))

    def test_loads_minimal(self):
        p = load_profile(self.toml)
        self.assertEqual(len(p.categories), 2)
        self.assertEqual(len(p.projects), 3)
        self.assertEqual(len(p.contributions), 1)
        self.assertEqual(p.intro, ("One.", "Two."))
        self.assertEqual(p.spotlight("a").id, "recoverkit")
        self.assertEqual([x.id for x in p.others("a")], ["second"])
        self.assertEqual(p.others("b"), [])
        self.assertEqual(p.spotlight("a").banner.images, ("shot.png",))

    def test_repo_url(self):
        p = load_profile(self.toml)
        self.assertEqual(p.repo_url(p.spotlight("a")), "https://github.com/007hacky007/RecoverKit")

    def test_pulls_url(self):
        p = load_profile(self.toml)
        self.assertEqual(
            p.pulls_url(p.contributions[0]),
            "https://github.com/c9dev/penguin-mail/pulls?q=author:007hacky007",
        )

    def test_rejects_unknown_layout(self):
        self.assertConfigError("layout", '[[category]]\n', '[[category]]\nlayout = "grid"\n')

    def test_rejects_two_spotlights(self):
        self.assertConfigError(
            "a", 'icon = "b.png"\n',
            'icon = "b.png"\n[project.banner]\nstyle = "terminal"\nkicker = "K"\ntitle = "T"\ntext = "X"\nlines = ["x"]\n',
        )

    def test_rejects_no_spotlight(self):
        block = '[project.banner]\nstyle = "terminal"\nkicker = "K"\ntitle = "T"\ntext = "X"\nlines = ["› run"]\n'
        self.assertConfigError("category b", block, "")

    def test_rejects_unknown_category(self):
        self.assertConfigError("nope", 'category = "a"\nblurb = "Blurb."\nicon = "b.png"', 'category = "nope"\nblurb = "Blurb."\nicon = "b.png"')

    def test_rejects_duplicate_id(self):
        self.assertConfigError("third", 'id = "second"', 'id = "third"')

    def test_rejects_missing_file(self):
        self.assertConfigError("missing.png", 'icon = "b.png"', 'icon = "missing.png"')
        self.toml.write_text(self.text.replace('images = ["shot.png"]', 'images = ["gone.png"]'), encoding="utf-8")
        with self.assertRaises(ConfigError) as cm:
            load_profile(self.toml)
        self.assertIn("gone.png", str(cm.exception))

    def test_rejects_unknown_style(self):
        self.assertConfigError("fancy", 'style = "window"', 'style = "fancy"')

    def test_rejects_long_name(self):
        self.assertConfigError("second", 'name = "Second"', 'name = "' + "x" * 25 + '"')

    def test_accepts_24_char_name(self):
        p = self.load_with('name = "Second"', 'name = "' + "x" * 24 + '"')
        self.assertEqual(len(p.others("a")[0].name), 24)

    def test_rejects_unicode_dash(self):
        for ch in [chr(c) for c in (0x2010, 0x2013, 0x2014, 0x2015, 0x2212)]:
            with self.subTest(ch=repr(ch)):
                with self.assertRaises(ConfigError):
                    self.load_with('lead = "Lead A."', f'lead = "Lead {ch} A."')

    def test_rejects_unicode_dash_in_lists(self):
        with self.assertRaises(ConfigError):
            self.load_with('intro = ["One.", "Two."]', 'intro = ["One ' + chr(0x2014) + ' two.", "Two."]')

    def test_style_requirements(self):
        cases = [
            ('images = ["shot.png"]', "images = []"),  # window needs 1-2
            ('images = ["shot.png"]', 'images = ["shot.png", "shot.png", "shot.png"]'),
            ('lines = ["› run"]', "lines = []"),  # terminal needs >= 1
        ]
        for old, new in cases:
            with self.subTest(new=new):
                with self.assertRaises(ConfigError):
                    self.load_with(old, new)
        for style, imgs in [("bleed", 2), ("before_after", 2), ("bleed", 0)]:
            with self.subTest(style=style, imgs=imgs):
                listing = ", ".join(['"shot.png"'] * imgs)
                t = self.text.replace('style = "window"', f'style = "{style}"').replace('images = ["shot.png"]', f"images = [{listing}]")
                self.toml.write_text(t, encoding="utf-8")
                with self.assertRaises(ConfigError):
                    load_profile(self.toml)
        for style in ["bleed", "before_after"]:
            with self.subTest(ok=style):
                self.toml.write_text(self.text.replace('style = "window"', f'style = "{style}"'), encoding="utf-8")
                self.assertEqual(load_profile(self.toml).spotlight("a").banner.style, style)


if __name__ == "__main__":
    unittest.main()
