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

from __future__ import annotations

import math
from typing import cast

from boxes import *
from boxes.args import FloatStepper
from boxes.drawing import Context
from boxes.generators.game.scrabble_frame._backing import Point, hole_outlines
from boxes.generators.game.scrabble_frame._layout import Layout, arrange, normalize_words
from boxes.settings.font_settings import FontSettings

# Letter values of the French and English editions of the game.
POINTS: dict[str, dict[str, int]] = {
    "fr": {
        **dict.fromkeys("AEILNORSTU", 1), **dict.fromkeys("DGM", 2),
        **dict.fromkeys("BCP", 3), **dict.fromkeys("FHV", 4),
        **dict.fromkeys("JQ", 8), **dict.fromkeys("KWXYZ", 10),
    },
    "en": {
        **dict.fromkeys("AEILNORSTU", 1), **dict.fromkeys("DG", 2),
        **dict.fromkeys("BCMP", 3), **dict.fromkeys("FHVWY", 4),
        "K": 5, **dict.fromkeys("JX", 8), **dict.fromkeys("QZ", 10),
    },
}


class ScrabbleFrame(Boxes):
    """Letter tiles of a word list laid out as a crossword, for a picture frame"""

    ui_group = "Game"
    tags: list[str] = ["new"]

    description = """
Enter a list of words (first names of a family, for example), one per line or
separated by commas. The generator finds the most compact crossword grid where
the words cross on a shared letter, then cuts one square tile per letter of the
grid, with the letter engraved and, if wanted, its value in points.

Accents are removed and words are upper-cased. A word that shares no letter with
the others can't be placed: it is listed in green on the plan, without tiles.

The assembly plan (in green, never sent to the laser) shows where each tile goes.

Optional backing at the inner size of the frame, with the grid centred on it:
the place of each tile is either engraved, to glue the tiles on it, or cut out,
to drop them in before gluing the backing on a board. In the cut-out backing,
tiles that touch share one hole, so no thin bridge is left between them. The
backing grows if the grid does not fit the frame.
"""

    words: str = "AXEL\nMARIE\nLEO\nEMMA\nHUGO\nCHLOE"
    tile_size: float = 19.0
    corner_radius: float = 1.0
    points: str = "fr"
    points_size: float = 4.0
    plan: bool = True
    plan_gap: float = 20.0
    backing: str = "none"
    frame_width: float = 210.0
    frame_height: float = 297.0
    tile_gap: float = 1.0
    play: float = 0.2
    burn: float  # set by Boxes
    # Set by FontSettings.
    Font_font: str
    Font_size: float
    Font_bold: bool
    Font_italic: bool
    Font_font_as_path: bool

    def __init__(self) -> None:
        Boxes.__init__(self)
        self.addSettingsArgs(FontSettings, size=12.0)
        self.argparser.add_argument(
            "--words", action="store", type=str, default=self.words,
            help="Words to lay out, one per line or separated by commas")
        self.argparser.add_argument(
            "--tile_size", action="store", type=FloatStepper(0.5), default=self.tile_size,
            help="Side of a square tile [mm] (19 mm like the board game)")
        self.argparser.add_argument(
            "--corner_radius", action="store", type=FloatStepper(0.5), default=self.corner_radius,
            help="Radius of the tile corners [mm]")
        self.argparser.add_argument(
            "--points", action="store", type=str, default=self.points,
            choices=["none", "fr", "en"],
            help="Engrave the value of each letter: none, French or English edition")
        self.argparser.add_argument(
            "--points_size", action="store", type=FloatStepper(0.5), default=self.points_size,
            help="Font size of the letter values [mm]")
        self.argparser.add_argument(
            "--plan", action="store", type=boolarg, default=self.plan,
            help="Draw the assembly plan (annotation only, not cut)")
        self.argparser.add_argument(
            "--plan_gap", action="store", type=FloatStepper(1.0), default=self.plan_gap,
            help="Distance between the tiles and the assembly plan [mm]")
        self.argparser.add_argument(
            "--backing", action="store", type=str, default=self.backing,
            choices=["none", "engraved", "holes"],
            help="Backing at the frame size: none, tile places engraved, or tile places cut out")
        self.argparser.add_argument(
            "--frame_width", action="store", type=FloatStepper(1.0), default=self.frame_width,
            help="Inner width of the frame, width of the backing [mm]")
        self.argparser.add_argument(
            "--frame_height", action="store", type=FloatStepper(1.0), default=self.frame_height,
            help="Inner height of the frame, height of the backing [mm]")
        self.argparser.add_argument(
            "--tile_gap", action="store", type=FloatStepper(0.5), default=self.tile_gap,
            help="Space between two neighbouring tiles on the backing [mm]")
        self.argparser.add_argument(
            "--play", action="store", type=FloatStepper(0.1), default=self.play,
            help="Extra room around the tiles in the cut-out backing [mm]")

    def _set_font(self) -> None:
        ctx = cast(Context, self.ctx)
        ctx.set_font(self.Font_font, bold=self.Font_bold, italic=self.Font_italic,
                     as_path=self.Font_font_as_path)

    def tile(self, letter: str, move: str = "") -> None:
        """One square tile: outline cut, letter and value engraved."""
        s = self.tile_size
        r = max(0.0, min(self.corner_radius, s / 2))
        if self.move(s, s, move, before=True):
            return
        with self.saved_context():
            self.moveTo(r, 0)
            self.polyline(*([s - 2 * r, (90, r)] * 4))
        self._set_font()
        value = POINTS.get(self.points, {}).get(letter)
        # Like the board game, the letter moves up-left to leave room for its value.
        center = s * 0.45 if value is not None else s / 2
        self.text(letter, center, s - center, align="middle center",
                  fontsize=self.Font_size, color=Color.ETCHING)
        if value is not None:
            margin = s * 0.1
            self.text(str(value), s - margin, margin, align="bottom right",
                      fontsize=self.points_size, color=Color.ETCHING)
        self.move(s, s, move)

    def draw_plan(self, layout: Layout) -> None:
        """Assembly plan at half scale, in the annotation color."""
        ctx = cast(Context, self.ctx)
        cell = self.tile_size / 2
        grid = layout.cells
        self._set_font()
        with self.saved_context():
            self.set_source_color(Color.ANNOTATIONS)
            for (row, col) in grid:
                ctx.rectangle(col * cell, (layout.rows - 1 - row) * cell, cell, cell)
            ctx.stroke()
        for (row, col), letter in grid.items():
            self.text(letter, (col + 0.5) * cell, (layout.rows - 0.5 - row) * cell,
                      align="middle center", fontsize=cell * 0.6, color=Color.ANNOTATIONS)
        notes = []
        if layout.unplaced:
            notes.append("Not placed (no shared letter): " + ", ".join(layout.unplaced))
        if not grid:
            notes.append("No word to lay out")
        for i, note in enumerate(notes):
            self.text(note, 0, -(i + 1) * cell, fontsize=cell * 0.5, color=Color.ANNOTATIONS)

    @restore
    @holeCol
    def outline_hole(self, points: list[Point], x0: float, y0: float) -> None:
        """Cut a closed outline of right-angled turns, clockwise (the hole on the right)."""
        n = len(points)
        sides: list[tuple[float, float]] = []
        for k in range(n):
            (ax, ay), (bx, by) = points[k], points[(k + 1) % n]
            sides.append((math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))))
        (ax, ay), (bx, by) = points[0], points[1 % n]
        length, heading = sides[0]
        rad = math.radians(heading)
        # Start in the middle of the first side, moved into the hole by the burn.
        self.moveTo(x0 + (ax + bx) / 2 + self.burn * math.sin(rad),
                    y0 + (ay + by) / 2 - self.burn * math.cos(rad), heading)
        self.edge(length / 2)
        for k in range(1, n + 1):
            self.corner((sides[k % n][1] - sides[k - 1][1] + 180) % 360 - 180)
            self.edge(sides[k % n][0] if k < n else length / 2)

    def backing_size(self, layout: Layout) -> tuple[float, float, float, float]:
        """Width and height of the backing, then of the grid on it."""
        s, gap = self.tile_size, self.tile_gap
        gw = max(0.0, layout.cols * (s + gap) - gap)
        gh = max(0.0, layout.rows * (s + gap) - gap)
        # At least half a tile of backing around the grid.
        return max(self.frame_width, gw + s), max(self.frame_height, gh + s), gw, gh

    def draw_backing(self, layout: Layout) -> None:
        """Backing plate with the tile places engraved or cut out, grid centred."""
        s, gap = self.tile_size, self.tile_gap
        pitch = s + gap
        bw, bh, gw, gh = self.backing_size(layout)
        x0, y0 = (bw - gw) / 2, (bh - gh) / 2
        ctx = cast(Context, self.ctx)
        r = max(0.0, min(self.corner_radius, s / 2))

        def fill() -> None:
            if self.backing == "holes":
                for points in hole_outlines(layout.cells, layout.rows, pitch, gap, self.play):
                    self.outline_hole(points, x0, y0)
            self._set_font()
            for (row, col), letter in sorted(layout.cells.items()):
                x = x0 + col * pitch
                y = y0 + (layout.rows - 1 - row) * pitch
                if self.backing == "engraved":
                    with self.saved_context():
                        self.set_source_color(Color.ETCHING)
                        self.moveTo(x + r, y)
                        self.polyline(*([s - 2 * r, (90, r)] * 4))
                        ctx.stroke()
                self.text(letter, x + s / 2, y + s / 2, align="middle center",
                          fontsize=s * 0.4, color=Color.ANNOTATIONS)
            if (bw, bh) != (self.frame_width, self.frame_height):
                self.text(f"Backing enlarged to {bw:.0f} x {bh:.0f} mm: the grid does not fit the frame",
                          x0, y0 - s / 2, fontsize=max(3.0, s * 0.2), color=Color.ANNOTATIONS)

        self.roundedPlate(bw, bh, 0, edge="e", extend_corners=False, callback=[fill])

    def render(self) -> None:
        layout = arrange(normalize_words(self.words))
        grid = layout.cells
        # Tiles in reading order of the grid, packed in a near-square block.
        letters = [grid[cell] for cell in sorted(grid)]
        per_row = max(1, math.ceil(math.sqrt(len(letters))))
        rows = [letters[i:i + per_row] for i in range(0, len(letters), per_row)]
        s = self.tile_size
        with self.saved_context():
            for row in reversed(rows):
                with self.saved_context():
                    for letter in row:
                        self.tile(letter, move="right")
                self.move(s, s, "up only", before=True)
        # Tiles end half a spacing before the last move position.
        x = per_row * (s + self.spacing) - self.spacing / 2 + self.plan_gap
        if self.backing != "none" and letters:
            with self.saved_context():
                self.moveTo(x, self.spacing / 2)
                self.draw_backing(layout)
            x += self.backing_size(layout)[0] + self.plan_gap
        if self.plan or layout.unplaced or not grid:
            if letters:
                self.moveTo(x, self.spacing / 2)
            self.draw_plan(layout)
