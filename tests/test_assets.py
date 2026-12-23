import re
import subprocess
import unittest
from pathlib import Path

from PIL import Image

from tools.model import load_profile

ROOT = Path(__file__).resolve().parent.parent
DASHES = re.compile("[" + chr(0x2010) + "-" + chr(0x2015) + chr(0x2212) + "]")
META_KEYS = {"exif", "xmp", "XML:com.adobe.xmp", "icc_profile", "comment", "Software", "Author", "Comment"}
RASTER = {".png", ".jpg", ".jpeg", ".webp"}


class AssetsTest(unittest.TestCase):
    def test_projects_toml_loads(self):
        p = load_profile(ROOT / "projects.toml")
        self.assertEqual([c.id for c in p.categories], ["ai", "home", "apps", "games"])
        self.assertEqual(
            {p.spotlight(c.id).id for c in p.categories},
            {"recoverkit", "frigate-abr", "linux-perf-debugging", "street-rod"},
        )
        self.assertEqual(len(p.contributions), 8)

    def test_assets_have_no_metadata(self):
        files = [f for f in (ROOT / "assets").rglob("*") if f.suffix.lower() in RASTER]
        self.assertTrue(files)
        for f in files:
            with self.subTest(f=f.name):
                info = Image.open(f).info
                self.assertFalse(META_KEYS & set(info), f"{f}: {sorted(info)}")
                self.assertFalse(getattr(Image.open(f), "text", {}), f"{f}: text chunks")

    def test_frigate_shot_has_no_black_frame(self):
        with Image.open(ROOT / "assets/shots/frigate-abr-menu.png") as im:
            g = im.convert("L")
        w, h = g.size
        top = g.crop((0, 0, w, 4)).getextrema()[1]
        right = g.crop((w - 4, 0, w, h)).getextrema()[1]
        self.assertGreater(top, 40, "top edge is a black border")
        self.assertGreater(right, 40, "right edge is a black border")

    def test_no_unicode_dashes_in_repo_text(self):
        tracked = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.split()
        exts = {".toml", ".py", ".md", ".svg", ".css", ".html"}
        for rel in tracked:
            path = ROOT / rel
            if path.suffix in exts:
                with self.subTest(f=rel):
                    self.assertIsNone(DASHES.search(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
