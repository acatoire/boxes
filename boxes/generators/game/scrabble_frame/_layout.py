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

"""Crossword layout of a word list, for the Scrabble frame generator.

The search is deterministic: the same word list always gives the same grid.
Words only touch through a shared letter where they cross: never side by
side, never end to end. Among all the grids found, the one with the smallest
bounding box wins (the final surface of the assembled tiles), then the most
square one, then the first in a fixed text order.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

Cell = tuple[int, int]  # (row, column), row 0 at the top

# Upper bound on the explored placements, so a long word list stays fast.
# It is a count, not a time limit: the result never depends on the machine.
MAX_NODES = 50_000


def normalize_words(text: str) -> list[str]:
    """Split *text* on new lines, commas or semicolons and clean each word.

    Words are upper-cased, accents are removed and anything that is not a
    letter A-Z is dropped. Empty entries and repeated words are skipped.
    """
    words: list[str] = []
    for raw in re.split(r"[\n,;]+", text):
        decomposed = unicodedata.normalize("NFKD", raw)
        word = "".join(c for c in decomposed if "A" <= c.upper() <= "Z").upper()
        if word and word not in words:
            words.append(word)
    return words


@dataclass(frozen=True)
class Placement:
    word: str
    row: int
    col: int
    horizontal: bool

    def cells(self) -> list[Cell]:
        dr, dc = (0, 1) if self.horizontal else (1, 0)
        return [(self.row + i * dr, self.col + i * dc) for i in range(len(self.word))]


@dataclass
class Layout:
    """A grid normalized so that its top-left cell is (0, 0)."""

    placements: list[Placement] = field(default_factory=list)
    unplaced: list[str] = field(default_factory=list)

    @property
    def cells(self) -> dict[Cell, str]:
        grid: dict[Cell, str] = {}
        for p in self.placements:
            for cell, letter in zip(p.cells(), p.word):
                grid[cell] = letter
        return grid

    @property
    def rows(self) -> int:
        return max((r for r, _ in self.cells), default=-1) + 1

    @property
    def cols(self) -> int:
        return max((c for _, c in self.cells), default=-1) + 1

    def as_text(self) -> str:
        """The grid as lines of text, '.' for an empty cell."""
        grid = self.cells
        return "\n".join(
            "".join(grid.get((r, c), ".") for c in range(self.cols))
            for r in range(self.rows))


class _Grid:
    """Mutable search state."""

    def __init__(self) -> None:
        self.letters: dict[Cell, str] = {}
        # Directions of the words through each cell (True = horizontal).
        self.dirs: dict[Cell, set[bool]] = {}

    def fits(self, p: Placement) -> bool:
        dr, dc = (0, 1) if p.horizontal else (1, 0)
        cells = p.cells()
        before = (p.row - dr, p.col - dc)
        after = (cells[-1][0] + dr, cells[-1][1] + dc)
        if before in self.letters or after in self.letters:
            return False
        crossings = 0
        for (r, c), letter in zip(cells, p.word):
            existing = self.letters.get((r, c))
            if existing is not None:
                if existing != letter or p.horizontal in self.dirs[(r, c)]:
                    return False
                crossings += 1
                continue
            # A new tile: nothing on its sides across the word direction.
            if (r + dc, c + dr) in self.letters or (r - dc, c - dr) in self.letters:
                return False
        return 0 < crossings < len(p.word)

    def add(self, p: Placement) -> list[Cell]:
        new: list[Cell] = []
        for cell, letter in zip(p.cells(), p.word):
            if cell not in self.letters:
                self.letters[cell] = letter
                self.dirs[cell] = set()
                new.append(cell)
            self.dirs[cell].add(p.horizontal)
        return new

    def remove(self, p: Placement, new: list[Cell]) -> None:
        for cell in p.cells():
            if cell in new:
                del self.letters[cell]
                del self.dirs[cell]
            else:
                self.dirs[cell].discard(p.horizontal)

    def bounds(self) -> tuple[int, int, int, int]:
        rows = [r for r, _ in self.letters]
        cols = [c for _, c in self.letters]
        return min(rows), min(cols), max(rows), max(cols)

    def candidates(self, word: str) -> list[Placement]:
        """Every valid placement of *word* crossing the grid, in a fixed order."""
        found: list[Placement] = []
        for (r, c), letter in sorted(self.letters.items()):
            dirs = self.dirs[(r, c)]
            for horizontal in (True, False):
                if horizontal in dirs:
                    continue
                for i, ch in enumerate(word):
                    if ch != letter:
                        continue
                    p = Placement(word, r - (0 if horizontal else i),
                                  c - (i if horizontal else 0), horizontal)
                    if p not in found and self.fits(p):
                        found.append(p)
        return found


def _normalized(placements: list[Placement]) -> list[Placement]:
    r0 = min(min(r for r, _ in p.cells()) for p in placements)
    c0 = min(min(c for _, c in p.cells()) for p in placements)
    return [Placement(p.word, p.row - r0, p.col - c0, p.horizontal) for p in placements]


def arrange(words: list[str], max_nodes: int = MAX_NODES) -> Layout:
    """Find the most compact crossword grid holding as many *words* as possible."""
    if not words:
        return Layout()
    # The longest word goes first, horizontal; ties keep the input order.
    order = sorted(range(len(words)), key=lambda i: -len(words[i]))
    first = words[order[0]]
    grid = _Grid()
    start = Placement(first, 0, 0, True)
    grid.add(start)

    # Score: (- words placed, area, longest side, text) – smaller is better.
    best: tuple[tuple[int, int, int, str], list[Placement]] | None = None
    placed: list[Placement] = [start]
    seen: set[frozenset[Placement]] = set()
    nodes = 0

    def score() -> tuple[int, int, int, str]:
        r0, c0, r1, c1 = grid.bounds()
        h, w = r1 - r0 + 1, c1 - c0 + 1
        text = Layout(_normalized(placed)).as_text()
        return (-len(placed), h * w, max(h, w), text)

    def search(remaining: list[str]) -> None:
        nonlocal best, nodes
        nodes += 1
        current = score()
        if best is None or current < best[0]:
            best = (current, list(placed))
        if not remaining or nodes >= max_nodes:
            return
        for word in remaining:
            rest = list(remaining)
            rest.remove(word)
            for p in grid.candidates(word):
                key = frozenset([*placed, p])
                if key in seen:
                    continue
                seen.add(key)
                new = grid.add(p)
                placed.append(p)
                # Area only grows: drop a branch that can't beat the best grid
                # once it can't place more words than the best one either.
                r0, c0, r1, c1 = grid.bounds()
                area = (r1 - r0 + 1) * (c1 - c0 + 1)
                if (best is None or -len(placed) - len(rest) < best[0][0]
                        or area <= best[0][1]):
                    search(rest)
                placed.pop()
                grid.remove(p, new)
                if nodes >= max_nodes:
                    return

    search([words[i] for i in order[1:]])
    assert best is not None
    kept = _normalized(best[1])
    kept_words = [p.word for p in kept]
    return Layout(kept, [w for w in words if w not in kept_words])
