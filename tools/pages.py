"""Self-contained HTML pages for banners and tiles, ready for a headless screenshot."""

from __future__ import annotations

from html import escape
from pathlib import Path

from tools.model import Project

BANNER_SIZE = (900, 260)
TILE_SIZE = (120, 128)
TILE_TEXT = {"light": "#1f2328", "dark": "#e6edf3"}
PROMPT = "› "


def _css(root: Path) -> str:
    return (root / "templates" / "style.css").read_text(encoding="utf-8")


def _page(root: Path, body: str, extra_css: str = "") -> str:
    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
        + _css(root)
        + extra_css
        + "</style></head><body>"
        + body
        + "</body></html>"
    )


def _uri(root: Path, rel: str) -> str:
    return (root / rel).resolve().as_uri()


def _bg(root: Path, rel: str) -> str:
    return f"background-image: url('{_uri(root, rel)}')"


def _visual(project: Project, root: Path) -> tuple[str, str]:
    """Return (style attribute for the banner, inner HTML of the right-hand visual)."""
    b = project.banner
    gradient = f"background: linear-gradient(120deg, {b.colors[0]}, {b.colors[1]})"
    if b.style == "window":
        shots = [f'<div class="shot" style="{_bg(root, b.images[0])}"></div>']
        if len(b.images) > 1:
            shots.insert(0, f'<div class="shot two" style="{_bg(root, b.images[1])}"></div>')
        return gradient, "".join(shots)
    if b.style == "bleed":
        style = f"{_bg(root, b.images[0])}; background-position: {b.position}; background-size: {b.size}"
        return style, ""
    if b.style == "before_after":
        pic = (
            f'<div class="pic" style="{_bg(root, b.images[0])}; background-position: {b.position}">'
            f'<div class="seam"></div><span class="lb l">{escape(b.labels[0])}</span>'
            f'<span class="lb r">{escape(b.labels[1])}</span></div>'
        )
        return "", pic
    if b.style == "terminal":
        rows = []
        for line in b.lines:
            if line.startswith(PROMPT):
                rows.append(f'<span class="c">{escape(PROMPT)}</span>{escape(line[len(PROMPT):])}')
            else:
                rows.append(escape(line))
        return gradient, '<div class="term">' + "\n".join(rows) + "</div>"
    raise ValueError(f"unknown banner style {b.style}")


def banner_html(project: Project, root: Path) -> str:
    b = project.banner
    style, visual = _visual(project, root)
    text = (
        f'<div class="tx"><img class="i" src="{_uri(root, project.icon)}" alt="">'
        f'<div class="k" style="color: {b.accent}">{escape(b.kicker)}</div>'
        f'<div class="h">{escape(b.title)}</div><div class="d">{escape(b.text)}</div></div>'
    )
    attr = f' style="{style}"' if style else ""
    return _page(root, f'<div class="banner {b.style}"{attr}>{text}{visual}</div>')


def tile_html(project: Project, theme: str, root: Path) -> str:
    if theme not in TILE_TEXT:
        raise ValueError(f"unknown theme {theme!r}")
    body = (
        f'<div class="tile"><img src="{_uri(root, project.icon)}" alt="">'
        f'<div class="n">{escape(project.name)}</div></div>'
    )
    return _page(root, body, f" html, body {{ background: transparent; }} .tile .n {{ color: {TILE_TEXT[theme]}; }}")
