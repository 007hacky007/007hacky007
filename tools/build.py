"""Build the profile: render banners and tiles, then write README.md.

Run from anywhere: python3 tools/build.py
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import render  # noqa: E402
from tools.model import ConfigError, Profile, load_profile  # noqa: E402
from tools.pages import BANNER_SIZE, TILE_SIZE, banner_html, tile_html  # noqa: E402
from tools.readme import banner_path, render_readme, tile_path  # noqa: E402

BUDGET = {"banner": 300 * 1024, "tile": 30 * 1024}
# At 2x the icon ends at y=148 and two caption lines end by y=227 (see templates/style.css).
CAPTION_TOP, CAPTION_LIMIT = 150, 228


def tile_overflows(img) -> bool:
    """True if a tile caption touches the side edges or runs onto a third line."""
    alpha = img.getchannel("A")
    w, h = alpha.size
    caption = alpha.crop((0, CAPTION_TOP, w, h))
    box = caption.getbbox()
    if box is None:
        return False
    left, _, right, bottom = box
    return left <= 1 or right >= w - 1 or CAPTION_TOP + bottom > CAPTION_LIMIT


@dataclass(frozen=True)
class Job:
    kind: str
    out: str
    html: str
    width: int
    height: int


def jobs(profile: Profile, root: Path) -> list[Job]:
    out = []
    for p in profile.projects:
        if p.banner:
            out.append(Job("banner", banner_path(p), banner_html(p, root), *BANNER_SIZE))
        # every project gets a tile, the spotlight too, so its icon also sits in the row under the banner
        for theme in ("dark", "light"):
            out.append(Job("tile", tile_path(p, theme), tile_html(p, theme, root), *TILE_SIZE))
    return out


def over_budget(sizes: list[tuple[str, str, int]]) -> list[str]:
    return [path for path, kind, size in sizes if size > BUDGET[kind]]


def _run(job: Job, root: Path) -> tuple[str, str, int]:
    img = render.screenshot(job.html, job.width, job.height)
    if job.kind == "tile" and tile_overflows(img):
        raise ValueError(f"{job.out}: project name does not fit in two lines, shorten it in projects.toml")
    dest = root / job.out
    (render.save_banner if job.kind == "banner" else render.save_tile)(img, dest)
    return job.out, job.kind, dest.stat().st_size


def main(root: Path = ROOT) -> int:
    try:
        profile = load_profile(root / "projects.toml")
    except ConfigError as e:
        print(f"projects.toml: {e}", file=sys.stderr)
        return 1
    todo = jobs(profile, root)
    images = root / "images"
    images.mkdir(exist_ok=True)
    keep = {root / j.out for j in todo}
    for stale in images.iterdir():
        if stale not in keep:
            stale.unlink()
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            sizes = list(pool.map(lambda j: _run(j, root), todo))
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1
    (root / "README.md").write_text(render_readme(profile), encoding="utf-8")
    for path, kind, size in sizes:
        print(f"{size / 1024:7.1f} KB  {path}")
    print(f"README.md written, {len(sizes)} images")
    bad = over_budget(sizes)
    if bad:
        print("over budget: " + ", ".join(bad), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
