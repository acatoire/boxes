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

"""Artists of the Miniature Workshop and their drawings.

Every artist has a folder under ``artists/``::

    artists/<artist>/
        artist.json          # profile: name, bio, license, links, test
        character/  pet/  base/  deco/   # svg drawings + names.json

``artist.json``::

    {
      "name": "LoFi Layers",
      "bio": "One or two sentences, in English (translated in po/*.po).",
      "license": "What the drawings may be used for (translated).",
      "links": {"Patreon": "https://..."},
      "test": false
    }

A ``test`` artist is listed last and never picked at random.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass, field

ARTISTS_DIR = pathlib.Path(__file__).parent / "artists"
PROFILE_FILE = "artist.json"
KINDS = ("character", "pet", "base", "deco")


@dataclass(frozen=True)
class Artist:
    slug: str
    folder: pathlib.Path
    name: str
    bio: str = ""
    license: str = ""
    links: dict[str, str] = field(default_factory=dict)
    test: bool = False

    def kind_folder(self, kind: str) -> pathlib.Path:
        return self.folder / kind

    def profile(self) -> dict[str, object]:
        """The fields shown in the artist's profile in the web UI."""
        return {"name": self.name, "bio": self.bio, "license": self.license, "links": dict(self.links)}


def _load_artist(folder: pathlib.Path) -> Artist:
    data: dict[str, object] = {}
    try:
        loaded = json.loads((folder / PROFILE_FILE).read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            data = loaded
    except (OSError, ValueError):
        pass
    links = data.get("links")
    return Artist(
        slug=folder.name,
        folder=folder,
        name=str(data.get("name") or folder.name.replace("-", " ").title()),
        bio=str(data.get("bio") or ""),
        license=str(data.get("license") or ""),
        links={str(k): str(v) for k, v in links.items()} if isinstance(links, dict) else {},
        test=bool(data.get("test", False)),
    )


def discover_artists(root: pathlib.Path | None = None) -> list[Artist]:
    """Every artist folder of *root*: real artists by name, then test artists."""
    root = root or ARTISTS_DIR
    if not root.is_dir():
        return []
    artists = [_load_artist(p) for p in root.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))]
    return sorted(artists, key=lambda a: (a.test, a.name.lower(), a.slug))


def kind_folders(kind: str, root: pathlib.Path | None = None) -> dict[str, pathlib.Path]:
    """``{artist slug: folder}`` of the artists having drawings of *kind*."""
    return {a.slug: a.kind_folder(kind) for a in discover_artists(root) if a.kind_folder(kind).is_dir()}
