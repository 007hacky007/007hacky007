"""Screenshot HTML with headless Chrome and encode the result without metadata."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def _chrome() -> str:
    return os.environ.get("CHROME", CHROME)


def screenshot(html: str, width: int, height: int, scale: int = 2) -> Image.Image:
    chrome = _chrome()
    if not Path(chrome).exists():
        raise RuntimeError(f"Chrome not found at {chrome} (set CHROME to its path)")
    with tempfile.TemporaryDirectory() as tmp:
        page, shot = Path(tmp) / "page.html", Path(tmp) / "shot.png"
        page.write_text(html, encoding="utf-8")
        cmd = [
            chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
            "--disable-extensions", f"--user-data-dir={Path(tmp) / 'profile'}",
            f"--force-device-scale-factor={scale}", "--default-background-color=00000000",
            f"--window-size={width},{height}", f"--screenshot={shot}", page.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if res.returncode != 0 or not shot.exists():
            raise RuntimeError(f"Chrome failed ({res.returncode}): {res.stderr.strip()[-500:]}")
        with Image.open(shot) as im:
            im = im.convert("RGBA")
            # Rebuild from raw pixels so nothing from the source file survives.
            return Image.frombytes("RGBA", im.size, im.tobytes())


def _pixels(img: Image.Image) -> Image.Image:
    img = img.convert("RGBA")
    return Image.frombytes("RGBA", img.size, img.tobytes())


def save_banner(img: Image.Image, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    _pixels(img).save(out, "WEBP", quality=82, method=6)


def save_tile(img: Image.Image, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    q = _pixels(img).quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    q.save(out, "PNG", optimize=True)
