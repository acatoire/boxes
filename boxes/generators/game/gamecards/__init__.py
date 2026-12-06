# Copyright (C) 2013-2016 Florian Festi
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

from typing import cast

from boxes import *
from boxes.args import FloatStepper, IntStepper
from boxes.drawing import Context
from boxes.settings.font_settings import FontSettings

# Common card formats: name -> (width, height) in mm.
CARD_FORMATS: dict[str, tuple[float, float]] = {
    # Magic, Pokémon, Lorcana, One Piece, Flesh and Blood, Star Wars Unlimited, Digimon,
    # Dragon Ball Super, Altered, KeyForge, Netrunner…
    "tcg_standard": (63.0, 88.0),
    # Yu-Gi-Oh!, Cardfight!! Vanguard, Weiss Schwarz, Battle Spirits, Buddyfight…
    "tcg_japanese": (59.0, 86.0),
    "tcg_oversized": (89.0, 127.0),  # oversized cards: Planechase, Archenemy, commanders
    "poker": (63.5, 88.9),          # 2.5 × 3.5 in
    "bridge": (57.0, 89.0),
    "tarot": (70.0, 120.0),
    "euro": (59.0, 92.0),           # standard European board games
    "mini_euro": (44.0, 68.0),
    "mini_american": (41.0, 63.0),
    "square": (70.0, 70.0),
    "business": (85.0, 55.0),       # business card
}


class GameCards(Boxes):
    """Cards in the usual game formats, with rounded corners and engraved text"""

    ui_group = "Game"
    tags: list[str] = ["new", "tcg"]

    description = """
Cards cut from thin material (plywood, MDF, acrylic, cardboard) in the usual game
formats, or any custom size:

* **TCG standard** 63 × 88 mm: Magic: The Gathering, Pokémon, Lorcana, One Piece,
  Flesh and Blood, Star Wars Unlimited, Digimon, Dragon Ball Super, Altered, KeyForge…
* **TCG japanese** 59 × 86 mm: Yu-Gi-Oh!, Cardfight!! Vanguard, Weiss Schwarz,
  Battle Spirits…
* **TCG oversized** 89 × 127 mm: oversized cards (Planechase, Archenemy, commanders).
* Poker 63.5 × 88.9, bridge 57 × 89, tarot 70 × 120, European 59 × 92, mini European
  44 × 68, mini American 41 × 63, square 70 × 70 and business card 85 × 55 mm.

Each card can carry engraved text:

* **Corner text** in the top-left corner, repeated upside down in the bottom-right one.
  A `#` is replaced by the number of the card (1, 2, 3…), so `#` alone numbers the cards.
* **Center text** in the middle; a literal `\\n` starts a new line.

Tip: 1.5 to 2 mm plywood gives sturdy cards that still shuffle.
"""

    # Values set by argparse at runtime.
    card_format: str = "tcg_standard"
    card_width: float = 63.0
    card_height: float = 88.0
    radius: float = 3.0
    count: int = 8
    columns: int = 4
    corner_text: str = "#"
    center_text: str = ""
    # FontSettings stubs
    font_size: float = 6.0
    font_font: str = "sans-serif"
    font_bold: bool = False
    font_italic: bool = False
    font_font_as_path: bool = True

    def __init__(self) -> None:
        Boxes.__init__(self)
        self.addSettingsArgs(FontSettings, prefix="font", size=self.font_size)
        self.buildArgParser()
        self.argparser.set_defaults(thickness=2.0)
        self.argparser.add_argument(
            "--card_format", action="store", type=str, default=self.card_format,
            choices=[*CARD_FORMATS, "custom"],
            help="tcg_standard 63×88 (Magic, Pokémon, Lorcana, One Piece…), "
                 "tcg_japanese 59×86 (Yu-Gi-Oh!, Vanguard…), tcg_oversized 89×127, "
                 "poker 63.5×88.9, bridge 57×89, tarot 70×120, euro 59×92, mini_euro 44×68, "
                 "mini_american 41×63, square 70×70, business 85×55 mm; "
                 "custom uses card_width and card_height")
        self.argparser.add_argument(
            "--card_width", action="store", type=FloatStepper(0.5), default=self.card_width,
            help="width of a card when card_format is custom [mm]")
        self.argparser.add_argument(
            "--card_height", action="store", type=FloatStepper(0.5), default=self.card_height,
            help="height of a card when card_format is custom [mm]")
        self.argparser.add_argument(
            "--radius", action="store", type=FloatStepper(0.5), default=self.radius,
            help="radius of the card corners [mm]")
        self.argparser.add_argument(
            "--count", action="store", type=IntStepper(1), default=self.count,
            help="number of cards")
        self.argparser.add_argument(
            "--columns", action="store", type=IntStepper(1), default=self.columns,
            help="number of cards per row")
        self.argparser.add_argument(
            "--corner_text", action="store", type=str, default=self.corner_text,
            help="text engraved in two opposite corners; # is replaced by the card number")
        self.argparser.add_argument(
            "--center_text", action="store", type=str, default=self.center_text,
            help="text engraved in the middle of each card (\\n for a new line)")

    def card_size(self) -> tuple[float, float]:
        """Width and height of one card [mm]."""
        if self.card_format in CARD_FORMATS:
            return CARD_FORMATS[self.card_format]
        return self.card_width, self.card_height

    def card(self, number: int, move: str = "") -> None:
        """One card: rounded outline, corner and center texts."""
        w, h = self.card_size()
        if self.move(w, h, move, before=True):
            return
        r = max(0.0, min(self.radius, w / 2, h / 2))
        self.roundedPlate(w, h, r, edge="e", extend_corners=False)

        size = self.font_size
        corner = self.corner_text.replace("#", str(number)).strip()
        if corner:
            margin = max(r, size * 0.5) + 1.0
            self.text(corner, margin, h - margin, align="top left",
                      fontsize=size, color=Color.ETCHING)
            self.text(corner, w - margin, margin, angle=180, align="top left",
                      fontsize=size, color=Color.ETCHING)
        center = self.center_text.replace("\\n", "\n").strip()
        if center:
            self.text(center, w / 2, h / 2, align="middle center",
                      fontsize=size * 1.5, color=Color.ETCHING)
        self.move(w, h, move)

    def render(self) -> None:
        w, h = self.card_size()
        if w <= 0 or h <= 0:
            raise ValueError("card_width and card_height must be positive")
        ctx = cast(Context, self.ctx)
        ctx.set_font(self.font_font, bold=self.font_bold, italic=self.font_italic,
                     as_path=self.font_font_as_path)
        count = max(1, self.count)
        columns = max(1, min(self.columns, count))
        for row in range(0, count, columns):
            with self.saved_context():
                for number in range(row + 1, min(row + columns, count) + 1):
                    self.card(number, move="right")
            self.card(row + 1, move="up only")
