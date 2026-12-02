import unittest
from pathlib import Path

from tools.preview import wrap

ROOT = Path(__file__).resolve().parent.parent


class PreviewTest(unittest.TestCase):
    def test_wrap_resolves_images_against_repo(self):
        out = wrap('<p><img src="images/x.png"></p>', ROOT)
        self.assertIn(f'<base href="{ROOT.as_uri()}/">', out)
        self.assertIn('<img src="images/x.png">', out)

    def test_wrap_follows_color_scheme(self):
        out = wrap("<p>x</p>", ROOT)
        self.assertIn('<meta name="color-scheme" content="light dark">', out)
        self.assertIn("@media (prefers-color-scheme: dark)", out)
        self.assertIn('class="markdown-body"', out)


if __name__ == "__main__":
    unittest.main()
