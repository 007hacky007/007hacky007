"""Load and validate projects.toml into plain dataclasses."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

LAYOUTS = ("tiles", "links")
BANNER_STYLES = ("window", "bleed", "before_after", "terminal")
MAX_NAME = 24
# U+2010..U+2015 and U+2212, built from code points so this file stays ASCII.
DASHES = re.compile("[" + chr(0x2010) + "-" + chr(0x2015) + chr(0x2212) + "]")
IMAGE_COUNT = {"window": (1, 2), "bleed": (1, 1), "before_after": (1, 1), "terminal": (0, 0)}


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Banner:
    style: str
    kicker: str
    title: str
    text: str
    colors: tuple[str, str] = ("#111111", "#000000")
    accent: str = "#ffffff"
    images: tuple[str, ...] = ()
    position: str = "center"
    size: str = "cover"
    labels: tuple[str, str] = ("Original", "Remastered")
    lines: tuple[str, ...] = ()


@dataclass(frozen=True)
class Project:
    id: str
    repo: str
    name: str
    category: str
    blurb: str
    icon: str
    banner: Banner | None


@dataclass(frozen=True)
class Category:
    id: str
    heading: str
    lead: str
    nav: str
    layout: str = "tiles"  # "links": one line of text links, no banner or icons


@dataclass(frozen=True)
class Contribution:
    name: str
    repo: str


@dataclass(frozen=True)
class Profile:
    user: str
    heading: str
    intro: tuple[str, ...]
    categories: tuple[Category, ...]
    projects: tuple[Project, ...]
    contributions: tuple[Contribution, ...]

    def spotlight(self, cat_id: str) -> Project:
        return next(p for p in self.projects if p.category == cat_id and p.banner)

    def others(self, cat_id: str) -> list[Project]:
        return [p for p in self.projects if p.category == cat_id and not p.banner]

    def repo_url(self, project: Project) -> str:
        return f"https://github.com/{self.user}/{project.repo}"

    def pulls_url(self, c: Contribution) -> str:
        return f"https://github.com/{c.repo}/pulls?q=author:{self.user}"


def _build(cls, data: dict, where: str):
    names = {f.name for f in fields(cls)}
    unknown = set(data) - names
    if unknown:
        raise ConfigError(f"{where}: unknown keys {sorted(unknown)}")
    try:
        return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in data.items()})
    except TypeError as e:
        raise ConfigError(f"{where}: {e}") from None


def _check_dashes(value, where: str) -> None:
    if isinstance(value, str):
        if DASHES.search(value):
            raise ConfigError(f"{where}: Unicode dash in {value!r}, use '-'")
    elif isinstance(value, (list, tuple)):
        for v in value:
            _check_dashes(v, where)
    elif isinstance(value, dict):
        for k, v in value.items():
            _check_dashes(v, f"{where}.{k}")


def load_profile(path: Path) -> Profile:
    path = Path(path)
    root = path.parent
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    _check_dashes(data, "projects")

    def need_file(rel: str, where: str) -> None:
        if not (root / rel).is_file():
            raise ConfigError(f"{where}: file not found: {rel}")

    prof = data.get("profile", {})
    categories = tuple(_build(Category, c, f"category {c.get('id')}") for c in data.get("category", []))
    cat_ids = [c.id for c in categories]
    for c in categories:
        if c.layout not in LAYOUTS:
            raise ConfigError(f"category {c.id}: unknown layout {c.layout}")

    projects, seen = [], set()
    for raw in data.get("project", []):
        raw = dict(raw)
        pid = raw.get("id", "?")
        where = f"project {pid}"
        if pid in seen:
            raise ConfigError(f"{where}: duplicate id {pid}")
        seen.add(pid)
        b = raw.pop("banner", None)
        banner = _build(Banner, b, f"{where} banner") if b is not None else None
        p = _build(Project, {**raw, "banner": banner}, where)
        if p.category not in cat_ids:
            raise ConfigError(f"{where}: unknown category {p.category}")
        if len(p.name) > MAX_NAME:
            raise ConfigError(f"{where}: name longer than {MAX_NAME} characters: {p.name!r}")
        need_file(p.icon, where)
        if banner:
            if banner.style not in BANNER_STYLES:
                raise ConfigError(f"{where}: unknown banner style {banner.style}")
            lo, hi = IMAGE_COUNT[banner.style]
            if banner.style != "terminal" and not lo <= len(banner.images) <= hi:
                raise ConfigError(f"{where}: style {banner.style} needs {lo}-{hi} images")
            if banner.style == "terminal" and not banner.lines:
                raise ConfigError(f"{where}: style terminal needs lines")
            for img in banner.images:
                need_file(img, where)
        projects.append(p)

    for cid in cat_ids:
        n = sum(1 for p in projects if p.category == cid and p.banner)
        if n != 1:
            raise ConfigError(f"category {cid}: needs exactly one spotlight project, found {n}")

    contributions = tuple(_build(Contribution, c, f"contribution {c.get('name')}") for c in data.get("contribution", []))
    try:
        return Profile(
            user=prof["user"],
            heading=prof["heading"],
            intro=tuple(prof["intro"]),
            categories=categories,
            projects=tuple(projects),
            contributions=contributions,
        )
    except KeyError as e:
        raise ConfigError(f"profile: missing {e}") from None
