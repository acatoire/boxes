# Copyright (C) 2026 boxes-acatoire contributors
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program.  If not, see <http://www.gnu.org/licenses/>.

"""Pre-rendered artist galleries of the Miniature Workshop.

The artist step of the web page shows a patchwork of the artist's drawings.
Rendering one loads ten drawings: too slow to do on every visit. The build
(``scripts/gen_artist_galleries.py``, run by the Dockerfile) renders a few of
them per artist as static files, ``<static>/artist-galleries/<artist>-<n>.svg``;
the page picks one and falls back to a live render when there is none.
An artist folder may hold a chosen patchwork, ``gallery.svg``: the build
then copies it as the artist's only one, so it never changes.
"""
from __future__ import annotations

import pathlib
import random
import re

from .library import discover_artists

GALLERY_FOLDER = "artist-galleries"
# Patchworks rendered per artist; the page shows one of them at random.
GALLERY_COUNT = 4
FIXED_GALLERY = "gallery.svg"  # in an artist folder: the patchwork to always show

_GALLERY_FILE = re.compile(r"(?P<slug>.+)-\d+\.svg")


def render_gallery(slug: str, seed: str) -> bytes:
    """The patchwork of artist *slug* as svg; the same *seed* gives the same drawings."""
    from . import MiniatureWorkshop  # the generator module imports the library too

    state = random.getstate()
    random.seed(seed)
    try:
        box = MiniatureWorkshop()
        box.parseArgs([f"--Artist={slug}", "--Artist_gallery=1"])
        box.metadata["reproducible"] = True
        box.open()
        box.render()
        return box.close().getvalue()
    finally:
        random.setstate(state)


def build_galleries(static_dir: pathlib.Path, count: int = GALLERY_COUNT) -> list[pathlib.Path]:
    """Render *count* patchworks per artist into *static_dir*; returns the files written.

    Files of a previous build are removed first, so an artist that is gone
    leaves nothing behind. An artist with a ``gallery.svg`` gets that one
    only; an artist without a character or a pet gets none.
    """
    folder = static_dir / GALLERY_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.svg"):
        old.unlink()
    written: list[pathlib.Path] = []
    for artist in discover_artists():
        fixed = artist.folder / FIXED_GALLERY
        if fixed.is_file():
            path = folder / f"{artist.slug}-0.svg"
            path.write_bytes(fixed.read_bytes())
            written.append(path)
            continue
        for index in range(count):
            try:
                data = render_gallery(artist.slug, f"{artist.slug}-{index}")
            except ValueError:
                break
            path = folder / f"{artist.slug}-{index}.svg"
            path.write_bytes(data)
            written.append(path)
    return written


def built_galleries(static_dir: pathlib.Path) -> dict[str, list[str]]:
    """``{artist slug: [file name, ...]}`` of the patchworks found in *static_dir*."""
    found: dict[str, list[str]] = {}
    for path in sorted((static_dir / GALLERY_FOLDER).glob("*.svg")):
        match = _GALLERY_FILE.fullmatch(path.name)
        if match:
            found.setdefault(match["slug"], []).append(path.name)
    return found
