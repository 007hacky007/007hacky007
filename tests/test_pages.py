import html
import re
import unittest
from pathlib import Path

from tools.model import load_profile
from tools.pages import banner_html, tile_html

ROOT = Path(__file__).resolve().parent.parent
PROFILE = load_profile(ROOT / "projects.toml")
SPOTS = {c.id: PROFILE.spotlight(c.id) for c in PROFILE.categories}


def css_px(selector: str) -> int:
    css = (ROOT / "templates" / "style.css").read_text(encoding="utf-8")
    m = re.search(re.escape(selector) + r"\s*\{[^}]*font-size:\s*(\d+)px", css)
    assert m, f"no font-size for {selector}"
    return int(m.group(1))


class BannerTest(unittest.TestCase):
    def test_banner_contains_text(self):
        for cid, p in SPOTS.items():
            with self.subTest(cid=cid):
                out = banner_html(p, ROOT)
                for s in (p.banner.kicker, p.banner.title, p.banner.text):
                    self.assertIn(html.escape(s), out)

    def test_banner_min_font_sizes(self):
        # Chosen so the description stays readable when a phone scales the banner to ~0.38x.
        self.assertGreaterEqual(css_px(".banner .d"), 21)
        self.assertGreaterEqual(css_px(".banner .h"), 36)
        self.assertGreaterEqual(css_px(".banner .k"), 15)

    def test_banner_style_class(self):
        for p in SPOTS.values():
            with self.subTest(style=p.banner.style):
                self.assertIn(f'class="banner {p.banner.style}"', banner_html(p, ROOT))

    def test_banner_uses_colors_and_images(self):
        p = SPOTS["apps"]
        out = banner_html(p, ROOT)
        for c in p.banner.colors:
            self.assertIn(c, out)
        for img in p.banner.images:
            self.assertIn((ROOT / img).as_uri(), out)

    def test_before_after_labels(self):
        out = banner_html(SPOTS["games"], ROOT)
        self.assertIn(">Original<", out)
        self.assertIn(">Remastered<", out)

    def test_terminal_lines(self):
        p = SPOTS["ai"]
        out = banner_html(p, ROOT)
        for line in p.banner.lines:
            self.assertIn(html.escape(line[2:] if line.startswith("› ") else line), out)
        self.assertEqual(out.count('class="c"'), sum(1 for l in p.banner.lines if l.startswith("› ")))

    def test_html_is_escaped(self):
        p = next(x for x in PROFILE.projects if x.id == "black-and-white-2")
        self.assertIn("Black &amp; White 2", tile_html(p, "dark", ROOT))
        self.assertNotIn("Black & White 2", tile_html(p, "dark", ROOT))


class TileTest(unittest.TestCase):
    def test_tile_theme_colors(self):
        p = PROFILE.others("apps")[0]
        light, dark = tile_html(p, "light", ROOT), tile_html(p, "dark", ROOT)
        self.assertIn("#1f2328", light)
        self.assertNotIn("#e6edf3", light)
        self.assertIn("#e6edf3", dark)
        for out in (light, dark):
            self.assertIn("background: transparent", out)

    def test_tile_rejects_unknown_theme(self):
        with self.assertRaises(ValueError):
            tile_html(PROFILE.others("apps")[0], "sepia", ROOT)

    def test_tile_icon_and_name(self):
        p = PROFILE.others("games")[0]
        out = tile_html(p, "dark", ROOT)
        self.assertIn((ROOT / p.icon).as_uri(), out)
        self.assertIn(html.escape(p.name), out)


class NoExternalTest(unittest.TestCase):
    def test_no_external_urls(self):
        outs = [banner_html(p, ROOT) for p in SPOTS.values()]
        outs += [tile_html(p, t, ROOT) for p in PROFILE.projects if not p.banner for t in ("dark", "light")]
        for out in outs:
            self.assertNotIn("http://", out)
            self.assertNotIn("https://", out)


if __name__ == "__main__":
    unittest.main()
