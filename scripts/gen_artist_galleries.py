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

"""gen_artist_galleries.py – pre-render the artist patchworks of the Miniature Workshop.

Usage::

    python scripts/gen_artist_galleries.py            # into static/artist-galleries/
    python scripts/gen_artist_galleries.py --count 6

Run at build time (see ``scripts/Dockerfile``): the web page then shows a
static file on its artist step instead of asking the server for a render.
The files are build output, ignored by git.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running from the repo root without installing the package.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from boxes.generators.miniature.galleries import GALLERY_COUNT, build_galleries  # noqa: E402  (after sys.path fix)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--static", type=Path, default=ROOT / "static", help="static folder of the web server")
    parser.add_argument("--count", type=int, default=GALLERY_COUNT, help="patchworks per artist")
    args = parser.parse_args()
    for path in build_galleries(args.static, args.count):
        print(path)


if __name__ == "__main__":
    main()
