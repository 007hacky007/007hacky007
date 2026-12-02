import os
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tools import render

HAVE_CHROME = Path(os.environ.get("CHROME", render.CHROME)).exists()
RED = '<!DOCTYPE html><html><body style="margin:0;background:transparent"><div style="width:900px;height:260px;background:#e11;border-radius:12px"></div></body></html>'


@unittest.skipUnless(HAVE_CHROME, "Chrome not installed")
class RenderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    @staticmethod
    def meta(f):
        with Image.open(f) as im:
            return im.format, dict(im.info), dict(getattr(im, "text", {}))

    def test_screenshot_size(self):
        img = render.screenshot(RED, 900, 260)
        self.assertEqual(img.size, (1800, 520))
        self.assertEqual(img.mode, "RGBA")

    def test_transparent_corner(self):
        img = render.screenshot(RED, 900, 260)
        self.assertEqual(img.getpixel((0, 0))[3], 0)
        self.assertEqual(img.getpixel((900, 260))[3], 255)

    def test_output_has_no_metadata(self):
        img = render.screenshot(RED, 900, 260)
        b, t = self.tmp / "b.webp", self.tmp / "t.png"
        render.save_banner(img, b)
        render.save_tile(img.resize((240, 256)), t)
        for f, fmt in ((b, "WEBP"), (t, "PNG")):
            with self.subTest(f=f.name):
                got, info, text = self.meta(f)
                self.assertEqual(got, fmt)
                self.assertFalse({"exif", "xmp", "icc_profile", "XML:com.adobe.xmp"} & set(info), info)
                self.assertFalse(text)

    def test_tile_keeps_alpha(self):
        img = render.screenshot(RED, 900, 260)
        t = self.tmp / "t.png"
        render.save_tile(img, t)
        with Image.open(t) as im:
            self.assertEqual(im.convert("RGBA").getpixel((0, 0))[3], 0)

    def test_tile_keeps_gradients(self):
        grad = Image.new("RGBA", (240, 256))
        grad.putdata([(x, (x * 3 + y) % 256, y, 255) for y in range(256) for x in range(240)])
        t = self.tmp / "g.png"
        render.save_tile(grad, t)
        with Image.open(t) as im:
            got = im.convert("RGBA")
        self.assertEqual(list(got.getdata()), list(grad.getdata()))

    def test_deterministic(self):
        outs = []
        for i in range(2):
            img = render.screenshot(RED, 900, 260)
            render.save_banner(img, self.tmp / f"b{i}.webp")
            render.save_tile(img, self.tmp / f"t{i}.png")
            outs.append(((self.tmp / f"b{i}.webp").read_bytes(), (self.tmp / f"t{i}.png").read_bytes()))
        self.assertEqual(outs[0], outs[1])

    def test_missing_chrome_is_clear(self):
        old = os.environ.get("CHROME")
        os.environ["CHROME"] = "/nonexistent/chrome"
        try:
            with self.assertRaises(RuntimeError) as cm:
                render.screenshot(RED, 900, 260)
            self.assertIn("/nonexistent/chrome", str(cm.exception))
        finally:
            if old is None:
                del os.environ["CHROME"]
            else:
                os.environ["CHROME"] = old


if __name__ == "__main__":
    unittest.main()
