"""Preview README.md the way GitHub will show it.

The README goes through GitHub's own markdown API (the real sanitizer), then is
wrapped in GitHub-like styles that follow the browser's light/dark setting.
Writes .superpowers/preview/index.html (git-ignored). Run: python3 tools/preview.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CSS = """
body { margin: 0; background: #ffffff; color: #1f2328; }
.markdown-body { box-sizing: border-box; max-width: 1012px; margin: 0 auto; padding: 32px;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
  font-size: 16px; line-height: 1.5; word-wrap: break-word; }
.markdown-body a { color: #0969da; text-decoration: none; }
.markdown-body h1, .markdown-body h2 { font-weight: 600; border-bottom: 1px solid #d1d9e0b3; padding-bottom: .3em; margin: 24px 0 16px; }
.markdown-body h1 { font-size: 2em; } .markdown-body h2 { font-size: 1.5em; }
.markdown-body p { margin: 0 0 16px; }
.markdown-body img { max-width: 100%; box-sizing: content-box; }
@media (prefers-color-scheme: dark) {
  body { background: #0d1117; color: #f0f6fc; }
  .markdown-body a { color: #4493f8; }
  .markdown-body h1, .markdown-body h2 { border-bottom-color: #3d444db3; }
}
@media (max-width: 767px) { .markdown-body { padding: 16px; } }
"""


def wrap(body: str, root: Path) -> str:
    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="color-scheme" content="light dark">'
        f'<base href="{root.as_uri()}/"><style>{CSS}</style></head>'
        f'<body><article class="markdown-body">{body}</article></body></html>'
    )


def gfm(markdown: str) -> str:
    res = subprocess.run(
        ["gh", "api", "markdown", "-f", "mode=gfm", "-f", "context=007hacky007/007hacky007", "-f", f"text={markdown}"],
        capture_output=True, text=True, check=True,
    )
    return res.stdout


def main(root: Path = ROOT) -> int:
    body = gfm((root / "README.md").read_text(encoding="utf-8"))
    out = root / ".superpowers" / "preview" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(wrap(body, root), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
