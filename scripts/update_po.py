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
"""Merge po/boxes.py.pot into every po/<lang>.po and compile locale/<lang>/LC_MESSAGES/boxes.py.mo.

Usage (from the repository root, after regenerating po/boxes.py.pot):
    python scripts/update_po.py

Uses the GNU gettext tools (msgmerge, msgfmt), like the extraction step (xgettext).
Strings whose English text changed are kept as "fuzzy" suggestions: they are not
used until a translator reviews them and removes the fuzzy flag.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
POT_FILE = REPO_ROOT / "po" / "boxes.py.pot"
LOCALE_DIR = REPO_ROOT / "locale"


def main() -> None:
    for po in sorted((REPO_ROOT / "po").glob("*.po")):
        lang = po.stem
        subprocess.run(["msgmerge", "--quiet", "--update", "--no-fuzzy-matching", "--backup=none", "--width=79", str(po), str(POT_FILE)],
                       check=True)
        mo = LOCALE_DIR / lang / "LC_MESSAGES" / "boxes.py.mo"
        mo.parent.mkdir(parents=True, exist_ok=True)
        stats = subprocess.run(["msgfmt", "--check-format", "--statistics", "-o", str(mo), str(po)],
                               check=True, capture_output=True, text=True)
        print(f"{lang}: {stats.stderr.strip()}")


if __name__ == "__main__":
    main()
