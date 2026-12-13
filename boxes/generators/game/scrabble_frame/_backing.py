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

"""Outlines of the cut-out backing of the Scrabble frame.

In the cut-out backing, tiles that touch share one hole: cutting one hole per
tile would leave a bridge of ``gap - 2 * play`` between two neighbours, too thin
to survive the laser (or negative, with overlapping cuts).
"""

from __future__ import annotations

from collections.abc import Iterable

Cell = tuple[int, int]  # (row, column), row 0 at the top
Point = tuple[float, float]
_Lattice = tuple[int, int]


def _sign(v: int) -> int:
    return (v > 0) - (v < 0)


def _turn(a: _Lattice, b: _Lattice, c: _Lattice) -> int:
    """Cross product of a→b and b→c: negative for a right turn."""
    return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])


def hole_outlines(cells: Iterable[Cell], rows: int, pitch: float, gap: float,
                  play: float) -> list[list[Point]]:
    """Outlines of the holes that receive the tiles, one per group of touching tiles.

    Tile (row, col) covers ``[col * pitch, col * pitch + pitch - gap]`` in x and
    ``[(rows - 1 - row) * pitch, ... + pitch - gap]`` in y (y grows upwards). Every
    outline keeps *play* around its tiles and fills the gaps between them. The
    points of an outline go clockwise: the hole is on the right.
    """
    # Directed edges of every cell square on the integer lattice, clockwise, y up.
    # An edge shared by two cells appears once in each direction and is dropped.
    edges: set[tuple[_Lattice, _Lattice]] = set()
    for r, c in cells:
        i, j = c, rows - 1 - r
        corners = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            if (b, a) in edges:
                edges.remove((b, a))
            else:
                edges.add((a, b))

    outgoing: dict[_Lattice, list[_Lattice]] = {}
    for a, b in sorted(edges):
        outgoing.setdefault(a, []).append(b)

    loops: list[list[_Lattice]] = []
    while outgoing:
        start = min(outgoing)
        loop = [start]
        prev, here = start, outgoing[start].pop(0)
        if not outgoing[start]:
            del outgoing[start]
        while here != start:
            loop.append(here)
            # Where two holes touch at a corner, turn right to keep them apart.
            nxt = min(outgoing[here], key=lambda point: _turn(prev, here, point))
            outgoing[here].remove(nxt)
            if not outgoing[here]:
                del outgoing[here]
            prev, here = here, nxt
        # Keep the corners only, not the points in the middle of a straight run.
        n = len(loop)
        loops.append([p for k, p in enumerate(loop) if _turn(loop[k - 1], p, loop[(k + 1) % n]) != 0])

    inset = gap / 2 - play  # from the middle of the gaps to the hole outline
    outlines: list[list[Point]] = []
    for loop in loops:
        n = len(loop)
        points: list[Point] = []
        for k, here in enumerate(loop):
            before, after = loop[k - 1], loop[(k + 1) % n]
            # Right-hand normals of the incoming and outgoing edges.
            n_in = (_sign(here[1] - before[1]), -_sign(here[0] - before[0]))
            n_out = (_sign(after[1] - here[1]), -_sign(after[0] - here[0]))
            points.append((here[0] * pitch - gap / 2 + inset * (n_in[0] + n_out[0]),
                           here[1] * pitch - gap / 2 + inset * (n_in[1] + n_out[1])))
        outlines.append(points)
    return outlines
