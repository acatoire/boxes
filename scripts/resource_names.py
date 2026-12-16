#!/usr/bin/env python3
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
"""Write the dictionaries of display names of the artwork folders.

Every folder of interchangeable artwork (svg files picked by name, see
``boxes/settings/resource_settings.py``) has a ``names.json`` file::

    {"dwarf-cleric": "Dwarf Cleric", ...}

The English name is shown in the drop-downs and is the msgid of the
translations in ``po/*.po``. This script adds the files that have no name yet
(with a name guessed from the file name, to be corrected by hand) and drops
the entries of files that are gone.

Usage::

    python scripts/resource_names.py           # update every names.json
    python scripts/resource_names.py --check   # exit 1 if one is out of date
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from boxes.settings.resource_settings import NAMES_FILE, discover_resources, resource_names  # noqa: E402

GENERATORS = ROOT / "boxes" / "generators"


def resource_folders() -> list[Path]:
    """Folders of artwork: svg files in a folder that is not a Python package.

    An artist's own folder (with its artist.json) is not one: its gallery.svg
    is a picture of the artist's drawings, not a drawing to pick.
    """
    folders = {path.parent for path in GENERATORS.rglob("*.svg")
               if not (path.parent / "__init__.py").exists() and not (path.parent / "artist.json").exists()}
    return sorted(folders)


def dictionary_text(folder: Path) -> str:
    """Up to date content of the ``names.json`` of *folder*."""
    return json.dumps(resource_names(folder), indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only report the dictionaries that are out of date")
    args = parser.parse_args()
    outdated = 0
    for folder in resource_folders():
        target = folder / NAMES_FILE
        wanted = dictionary_text(folder)
        if target.is_file() and target.read_text(encoding="utf-8") == wanted:
            continue
        outdated += 1
        if args.check:
            sys.stderr.write(f"{target.relative_to(ROOT)} is out of date ({len(discover_resources(folder))} files)\n")
        else:
            target.write_text(wanted, encoding="utf-8")
            sys.stdout.write(f"wrote {target.relative_to(ROOT)}\n")
    return 1 if args.check and outdated else 0


if __name__ == "__main__":
    sys.exit(main())
