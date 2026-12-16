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

import datetime
import math
import pathlib
import random
from dataclasses import dataclass, replace
from types import SimpleNamespace
from collections.abc import Callable
from typing import Protocol, cast

from boxes import Boxes, Color, FloatStepper, boolarg, file_slug
from boxes.drawing import Context
from boxes.fontmanager import text_advance, text_ink_extent
from boxes.i18n import N_
from boxes.settings.font_settings import FontSettings
from boxes.settings.resource_settings import (
    NONE_CHOICE,
    NamespacedChoice,
    ResourceSettings,
    namespaced_resources,
    resource_name,
    resource_path,
    split_namespaced,
)
from boxes.settings.text_settings import TextSettings, draw_text_block, measure_text_block

from . import library
from .library import ARTISTS_DIR, discover_artists
from .svgimport import SvgPiece, draw_piece, load_svg_piece, ops_bbox
from .svgscan import NEAR_MATCH_DISTANCE, nearest_role

# Drawings of the first artist (see library.py), kept for the tools and docs
# that work on one folder.
_FIRST_ARTIST = next((a for a in discover_artists() if not a.test), None)
_FIRST_FOLDER = _FIRST_ARTIST.folder if _FIRST_ARTIST else ARTISTS_DIR
CHARACTER_DIR = _FIRST_FOLDER / "character"
PET_DIR = _FIRST_FOLDER / "pet"
BASE_DIR = _FIRST_FOLDER / "base"


def kind_folders(kind: str) -> dict[str, pathlib.Path]:
    """``{artist: folder}`` of the drawings of *kind* ("character", "pet", "base").

    Reads ``ARTISTS_DIR`` of this module at call time, so tests can point it
    to other drawings.
    """
    return library.kind_folders(kind, ARTISTS_DIR)


def resolve_resource(kind: str, value: str | None) -> tuple[pathlib.Path, str] | None:
    """``(folder, stem)`` of the drawing *value* (``"<artist>/<stem>"`` or a
    bare stem), or None for "none" or an unknown drawing."""
    if not value or value == NONE_CHOICE:
        return None
    folders = kind_folders(kind)
    return split_namespaced(folders, NamespacedChoice(folders)(value))

# Fraction-of-piece-size layout for the peg holes overlaid on the Base
# artwork -- thickness-wide slots a character/pet peg is glued into.
_MINIATURE_HOLE_LENGTH = 15.0
_PET_HOLE_LENGTH = 12.0
_LEFT_HOLE_CX_FRACTION = 1 / 4
_RIGHT_HOLE_CX_FRACTION = 3 / 4
_PET_HOLE_CY_FRACTION = 1 / 3
# Smallest distance between a slot and the outline of an automatically sized base [mm].
_SLOT_MARGIN = 1.0

CUSTOM_CHOICE = "custom"
# Standard tabletop miniature base diameters: name -> (diameter [mm], entry
# shown in the base size drop-down). Who stands on which base comes from
# artists/lofi-layers/base/README.md.
BASE_SIZES: dict[str, tuple[float, str]] = {
    "25mm": (25.0, N_("25 mm – D&D Medium (humans, elves, orcs), HeroQuest heroes and monsters, "
                      "Warhammer small infantry")),
    "28.5mm": (28.5, N_("28.5 mm – Warhammer medium infantry")),
    "32mm": (32.0, N_("32 mm – Warhammer standard infantry (Space Marines), HeroQuest large monsters")),
    "40mm": (40.0, N_("40 mm – Warhammer heavy infantry and elites (Terminators), HeroQuest bosses")),
    "50mm": (50.0, N_("50 mm – D&D Large (ogres, trolls), Warhammer monsters")),
    "60mm": (60.0, N_("60 mm – Warhammer monsters and large vehicles")),
    "75mm": (75.0, N_("75 mm – D&D Huge (young dragons, giants)")),
    "80mm": (80.0, N_("80 mm – Warhammer large monsters")),
    "100mm": (100.0, N_("100 mm – D&D Gargantuan (ancient dragons), Warhammer very large monsters")),
    "130mm": (130.0, N_("130 mm – Warhammer largest monsters and vehicles")),
}
BASE_SIZE_LABELS: dict[str, str] = {
    **{name: label for name, (_, label) in BASE_SIZES.items()},
    CUSTOM_CHOICE: N_("custom – uses the custom base diameter"),
}

# A miniature scale is named after the height of a standing human measured
# from the sole to the eyes [mm]. Reference human: 1.75 m tall, eyes at 1.63 m.
EYE_HEIGHT = 1.63
CUSTOM_SCALE = CUSTOM_CHOICE
# Scale bar engraved next to the date: choice -> real length [m] and label.
SCALE_BARS: dict[str, tuple[float, str]] = {"1m": (1.0, "1 m"), "50cm": (0.5, "50 cm")}
SCALE_BAR_CHOICES = ["auto", *SCALE_BARS, "none"]
# name -> (height to the eyes [mm], entry shown in the scale drop-down)
# Base sizes of the D&D size categories, with the tallest real height [m] of
# each (8, 16 and 32 ft, plus 10 % for hats and raised weapons): a character
# alone at the D&D scale gets the one of its category when its base is chosen
# automatically (Medium and Small: 25 mm, Large: 50 mm, Huge: 75 mm,
# Gargantuan: 100 mm).
DND_BASE_SIZES: tuple[tuple[float, float], ...] = ((25.0, 2.7), (50.0, 5.4), (75.0, 10.8), (100.0, math.inf))
DND_SCALE = "28mm"

SCALES: dict[str, tuple[float, str]] = {
    "15mm": (15.0, N_("15 mm – historical wargames (human 16 mm tall)")),
    "25mm": (25.0, N_("25 mm – older miniatures (human 27 mm tall)")),
    "28mm": (28.0, N_("28 mm – D&D, HeroQuest, classic Warhammer (human 30 mm tall)")),
    "32mm": (32.0, N_("32 mm – recent Warhammer (human 34 mm tall)")),
    "54mm": (54.0, N_("54 mm – display figures (human 58 mm tall)")),
    "75mm": (75.0, N_("75 mm – display figures (human 80 mm tall)")),
}
SCALE_LABELS: dict[str, str] = {
    **{name: label for name, (_, label) in SCALES.items()},
    CUSTOM_SCALE: N_("custom – uses the custom scale below"),
}

# Generated tabs have a standard width per game scale, so that at one scale
# every miniature fits every base: a share of the scale (28 mm -> 10 mm),
# rounded to half a millimeter. Bases from _LARGE_BASE on carry large
# creatures and get a tab twice as wide; a pet gets half the standard width.
_TAB_SCALE_SHARE = 0.35
_LARGE_BASE = 50.0
_LARGE_TAB_FACTOR = 2.0
_PET_TAB_FACTOR = 0.5

# Share of the base diameter a generated tab may take at most, and share the
# feet (ground line) may cover before the base is reported as too small.
_MINIATURE_TAB_SHARE = 0.6
_MINIATURE_TAB_SHARE_WITH_PETS = 0.5
_PET_TAB_SHARE = 0.35
_MINIATURE_FOOT_SHARE = 0.9
_PET_FOOT_SHARE = 0.45


def _without_outline(piece: SvgPiece) -> SvgPiece:
    """Copy of a base *piece* without its own outer cut: the cut-colored
    shape that runs around the whole artwork (its round outline)."""
    def is_outline(color: str, ops: list[tuple]) -> bool:
        role, distance = nearest_role(color)
        box = ops_bbox(ops)
        if role != "OUTER_CUT" or distance is None or distance > NEAR_MATCH_DISTANCE or box is None:
            return False
        return box[2] - box[0] >= 0.95 * piece.width and box[3] - box[1] >= 0.95 * piece.height

    return replace(piece, shapes=[(color, ops) for color, ops in piece.shapes if not is_outline(color, ops)])


@dataclass
class _Placed:
    """One piece ready for the board: artwork, its scale and its generated tab."""
    piece: SvgPiece
    scale: float = 1.0
    tab: float = 0.0   # width of the generated base tab [mm], 0 = none
    lift: float = 0.0  # room kept under the artwork for the tab [mm]

    @property
    def width(self) -> float:
        return self.piece.width * self.scale

    @property
    def height(self) -> float:
        return self.piece.height * self.scale + self.lift

    @property
    def footprint(self) -> float:
        """Length of the ground line once scaled [mm], 0 without one."""
        ground = self.piece.ground
        return (ground[1] - ground[0]) * self.scale if ground else 0.0


class PieceDimensions(Protocol):
    width: float
    height: float


# Caption patterns, translated like the names (msgids listed in scripts/pages/js_strings.py
# because the web page builds the same caption).
CAPTION_WITH = "{character} with {pets}"
CAPTION_AND = "{first} and {second}"


def _identity(text: str) -> str:
    return text


def _compose_label(character: str | None, pet1: str | None, pet2: str | None,
                   translate: Callable[[str], str] = _identity) -> str:
    """Build "Character with Pet1 and Pet2" (or a subset of that) from raw
    resource names -- "" / "none" entries are skipped. Names come from the
    ``names.json`` dictionaries and go through *translate*."""
    def name(kind: str, value: str | None) -> str | None:
        found = resolve_resource(kind, value)
        return translate(resource_name(*found)) if found else None

    character_name = name("character", character)
    pet_names = [n for n in (name("pet", pet1), name("pet", pet2)) if n]
    pets = pet_names[0] if pet_names else ""
    if len(pet_names) == 2:
        pets = translate(CAPTION_AND).format(first=pet_names[0], second=pet_names[1])
    if character_name and pets:
        # The pets go on a second, smaller line.
        return translate(CAPTION_WITH).format(character=character_name + "\n", pets=pets).replace("\n ", "\n")
    return character_name or pets


def _draw_hole(
    boxes_obj: MiniatureWorkshop,
    piece: PieceDimensions,
    cx_fraction: float,
    cy_fraction: float,
    hole_length: float,
) -> None:
    """Draw one horizontal, thickness-tall peg hole centered at
    (*cx_fraction*, *cy_fraction*) of *piece*'s (width, height) -- position
    is expressed as a fraction so it still lands correctly however big the
    chosen base artwork is or however --Base_size scales it.

    Shrunk by ``2 * burn`` on both dimensions, same kerf compensation as
    :meth:`Boxes.hole`/:meth:`Boxes.rectangularHole` -- the laser removes
    roughly ``burn`` of material on each side of a cut line, so drawing the
    hole smaller by that much keeps the peg a tight fit instead of loose."""
    length = max(hole_length - 2 * boxes_obj.burn, 0.0)
    height = max(boxes_obj.thickness - 2 * boxes_obj.burn, 0.0)
    cx = piece.width * cx_fraction
    cy = piece.height * cy_fraction
    with boxes_obj.saved_context():
        ctx = cast(Context, boxes_obj.ctx)
        boxes_obj.set_source_color(Color.OUTER_CUT)
        ctx.rectangle(cx - length / 2, cy - height / 2, length, height)
        ctx.stroke()


def _draw_base_holes(
    boxes_obj: MiniatureWorkshop,
    piece: PieceDimensions,
    pet_count: int,
    miniature_length: float = _MINIATURE_HOLE_LENGTH,
    pet_lengths: tuple[float, float] = (_PET_HOLE_LENGTH, _PET_HOLE_LENGTH),
) -> None:
    """Draw the miniature peg hole plus whichever pet peg hole(s) fit
    *pet_count* -- no user toggle, this is fully automatic. Each hole is as
    long as the tab it receives (*miniature_length*, *pet_lengths* for the
    first and second pet):

     * 0 pets : miniature hole only, centered
     * 1 pet  : miniature hole moved up to the upper third (to leave the
                lower third clear), plus one pet hole -- right side by
                default, left if ``--Base_invert_pet_hole_side`` is set
     * 2 pets : miniature hole moved up, plus both pet holes
    """
    miniature_cy = 1 / 2 if pet_count == 0 else 2 / 3
    _draw_hole(boxes_obj, piece, 1 / 2, miniature_cy, miniature_length)

    if pet_count == 2:
        _draw_hole(boxes_obj, piece, _LEFT_HOLE_CX_FRACTION, _PET_HOLE_CY_FRACTION, pet_lengths[0])
        _draw_hole(boxes_obj, piece, _RIGHT_HOLE_CX_FRACTION, _PET_HOLE_CY_FRACTION, pet_lengths[1])
    elif pet_count == 1:
        cx_fraction = _LEFT_HOLE_CX_FRACTION if boxes_obj.Base_invert_pet_hole_side else _RIGHT_HOLE_CX_FRACTION
        _draw_hole(boxes_obj, piece, cx_fraction, _PET_HOLE_CY_FRACTION, pet_lengths[0])


class MiniatureWorkshop(Boxes):
    """Pick a main character, up to two optional pets and a base -- get one
    board with all pieces laid out ready to laser in a single job."""

    description = (
        "Combines pre-drawn miniature artwork (main character, up to two "
        "optional pets, base) into a single laser-ready board. Each piece "
        "keeps the colors it was authored with; run "
        "boxes.generators.miniature.svgscan over an asset folder to check "
        "those colors against this app's cut/etch palette before trusting "
        "a new file.\n\n"
        "Artwork that carries technical lines (a ground line and a scale "
        "line, see the miniature artwork guide in the documentation) is "
        "resized to the chosen game scale, and its base tab is generated "
        "to fit the material thickness, with a standard width per scale so "
        "that miniatures and bases can be swapped. Artwork without them "
        "keeps its own size and tab. A base too small for the miniature's "
        "feet is drawn in the error color (violet)."
    )

    ui_group = "Game"
    shop = ["archichouette"]
    tags = ["rpg", "🎲", "wargame"]

    Artist: str
    Artist_gallery: bool
    Character_resource: str
    Pet_resource: str
    Pet2_resource: str
    Base_resource: str
    Base_size: str
    Base_size_custom: float
    Base_shape: str
    Base_auto_size: bool
    Base_invert_pet_hole_side: bool
    Scale: str
    Scale_custom: float
    Show_technical_lines: bool
    Fill_outline: bool
    Scale_label: bool
    Scale_bar: str
    Board_corner_radius: float
    Auto_label: bool
    # Set by FontSettings (the caption font, also used for the date).
    Font_font: str
    Font_bold: bool
    Font_italic: bool
    Font_font_as_path: bool
    Font_size: float
    burn: float
    gap: float

    def __init__(self) -> None:
        Boxes.__init__(self)
        artists = discover_artists(ARTISTS_DIR)
        first = next((a for a in artists if not a.test), artists[0] if artists else None)
        # A random default comes from the first artist only.
        others = tuple(f"{a.slug}/" for a in artists if a is not first)
        # Form of the web page, in this order: the drawings, the scale and
        # base size, the same in detail, the caption, its font, the rest.
        with self.settingsGroup("Miniature choice"):
            # First, hidden once the artist is chosen (see static/generator.js).
            artist_group = self.argparser.add_argument_group("Artist Settings")
            artist_group.super_group = "Miniature choice"  # type: ignore[attr-defined]
            artist_group.prefix = "Artist"  # type: ignore[attr-defined]
            artist_action = artist_group.add_argument(
                "--Artist", action="store", type=str, default=first.slug if first else "",
                choices=[a.slug for a in artists] or [""],
                help="Artist of the drawings: the web page lists only their characters, pets and bases")
            artist_action.choice_labels = {a.slug: a.name for a in artists}  # type: ignore[attr-defined]
            # Profile of each artist, shown by the web page.
            artist_action.choice_info = {a.slug: a.profile() for a in artists}  # type: ignore[attr-defined]
            artist_group.add_argument(
                "--Artist_gallery", action="store", type=boolarg, default=False,
                help="Draw a random patchwork of the artist's characters and pets instead of the "
                     "miniature (the web page shows it while you choose an artist)")
            self.addSettingsArgs(ResourceSettings, prefix="Character",
                                  folders=kind_folders("character"), label="Main character",
                                  default="random", random_exclude=others)
            self.addSettingsArgs(ResourceSettings, prefix="Pet",
                                  folders=kind_folders("pet"), label="Pet", optional=True,
                                  default="random", random_exclude=others)
            self.addSettingsArgs(ResourceSettings, prefix="Pet2",
                                  folders=kind_folders("pet"), label="Second pet", optional=True,
                                  default=None)
            self.addSettingsArgs(ResourceSettings, prefix="Base",
                                  folders=kind_folders("base"), label="Base",
                                  optional=True, default="random", random_exclude=others)
        # Short titles: the group of one drop-down names it.
        for group in self.argparser._action_groups:
            title = self.CHOICE_TITLES.get(getattr(group, "prefix", ""))
            if title and (group.title or "").endswith(" Settings"):
                group.title = title

        scale = self.argparser.add_argument_group("Scale basic")
        scale.collapsed = False  # type: ignore[attr-defined]
        scale_action = scale.add_argument(
            "--Scale", action="store", type=str, default="28mm",
            choices=[*SCALES, CUSTOM_SCALE],
            help="Game scale: the height of a standing human from the sole to the eyes. "
                 "Only resizes artwork that carries a scale line")
        scale_action.choice_labels = SCALE_LABELS  # type: ignore[attr-defined]
        scale.add_argument(
            "--Base_auto_size", action="store", type=boolarg, default=True,
            help="Choose the base size from the miniature: the standard size closest to its "
                 "height, never one too small for its feet (a character alone at the 28 mm scale "
                 "gets a D&D size: 25, 50, 75 or 100 mm). Base size is then ignored")
        base_action = scale.add_argument(
            "--Base_size", action="store", type=str, default="40mm",
            choices=[*BASE_SIZES, CUSTOM_CHOICE],
            help="Diameter of the base, by the kind of miniature that stands on it in each game")
        base_action.choice_labels = BASE_SIZE_LABELS  # type: ignore[attr-defined]

        advanced = self.argparser.add_argument_group("Scale advance")
        advanced.collapsed = True  # type: ignore[attr-defined]
        advanced.add_argument(
            "--Scale_custom", action="store", type=FloatStepper(1.0), default=28.0,
            help="Height of a standing human from the sole to the eyes [mm], "
                 "used when Scale is custom")
        advanced.add_argument(
            "--Scale_bar", action="store", type=str, default="auto",
            choices=SCALE_BAR_CHOICES,
            help="Engrave a vertical bar measuring 1 m or 50 cm at the game scale in the middle "
                 "of the left margin. auto: 1 m if it fits, else 50 cm, else none")
        advanced.add_argument(
            "--Scale_label", action="store", type=boolarg, default=True,
            help="Engrave the game scale (28 mm...) in the middle of the right margin")
        advanced.add_argument(
            "--Base_size_custom", action="store", type=FloatStepper(1.0), default=40.0,
            help="Diameter of the base [mm], used when Base size is custom")
        advanced.add_argument(
            "--Base_shape", action="store", type=str, default="round",
            choices=["round", "square"],
            help="Outline of the base. square cuts a square as wide as the base size around "
                 "the artwork instead of its own round outline")
        advanced.add_argument(
            "--Base_invert_pet_hole_side", action="store", type=boolarg, default=False,
            help="With exactly one pet, put its peg hole on the left of the base instead of the right")

        # Seed the caption with the label the just-resolved character/pet
        # selections would produce, so editing it starts from real text
        # instead of an empty box (render() still recomputes it from
        # whatever is actually selected when --Auto_label is on).
        initial_label = _compose_label(
            self._resolved_default("Character_resource"),
            self._resolved_default("Pet_resource"),
            self._resolved_default("Pet2_resource"),
        )
        self.addSettingsArgs(TextSettings, text=initial_label)
        self.addSettingsArgs(FontSettings, size=8.0, font="unifrakturCook", secondary_size_coef=0.45)

        others_group = self.argparser.add_argument_group("Others")
        others_group.collapsed = True  # type: ignore[attr-defined]
        others_group.add_argument(
            "--gap", action="store", type=FloatStepper(0.5), default=1.0,
            help="Space between pieces on the board [mm]")
        others_group.add_argument(
            "--Board_corner_radius", action="store", type=FloatStepper(0.5), default=8.0,
            help="Corner radius of the outer cut border [mm] (0 = sharp right angles)")
        others_group.add_argument(
            "--Auto_label", action="store", type=boolarg, default=True,
            help="Keep the caption in sync with the selected character/pet names; "
                 "turn off to edit it freely without it being overwritten")
        others_group.add_argument(
            "--Fill_outline", action="store", type=boolarg, default=True,
            help="Draw every black (solid fill) area, artwork and texts, a second time as a blue "
                 "(etching) line: a layer of its own in the laser software, for a clean border")
        others_group.add_argument(
            "--Show_technical_lines", action="store", type=boolarg, default=False,
            help="Also draw the ground and scale lines of the artwork (orange, never sent to the laser)")

    # Group titles of the drawing drop-downs, by prefix.
    CHOICE_TITLES = {"Character": "Character", "Pet": "Pet", "Pet2": "Second pet", "Base": "Base design"}

    def _resolved_default(self, dest: str) -> str | None:
        """Look up the default just registered for argparse dest *dest*
        (e.g. the resource a "random" pick just landed on)."""
        for action in self.argparser._actions:
            if action.dest == dest:
                return action.default
        return None

    def base_height(self) -> float:
        """Height (diameter of a round base) the base is scaled to [mm], as set by Base size."""
        return self.Base_size_custom if self.Base_size == CUSTOM_CHOICE else BASE_SIZES[self.Base_size][0]

    def auto_base_size(self, character: _Placed | None, pets: list[_Placed]) -> float:
        """Standard base size for these pieces [mm]: the one closest to the
        height of the miniature (the tallest pet without a character), among
        those large enough for every pair of feet and for every slot. The
        largest size when none is.

        A character without pets at the D&D scale gets the base of its D&D
        size category instead, from its real height (25 mm for a human), or
        the next D&D size its feet need."""
        sizes = sorted(size for size, _ in BASE_SIZES.values())
        needs = [pet.footprint / _PET_FOOT_SHARE for pet in pets]
        if character is not None:
            needs.append(character.footprint / _MINIATURE_FOOT_SHARE)
        needed = max(needs, default=0.0)
        subject = [character] if character is not None else pets
        height = max((item.piece.height * item.scale for item in subject), default=0.0)
        large_enough = [size for size in sizes if size >= needed and self._slots_fit(size, character, pets)]
        if character is not None and not pets and self.Scale == DND_SCALE:
            meters = height / self.mm_per_meter()
            category = next(size for size, tallest in DND_BASE_SIZES if meters <= tallest)
            fitting = [size for size, _ in DND_BASE_SIZES if size >= category and size in large_enough]
            if fitting:
                return fitting[0]
        return min(large_enough or sizes[-1:], key=lambda size: abs(size - height))

    def _slots_fit(self, size: float, character: _Placed | None, pets: list[_Placed]) -> bool:
        """Whether every slot of a base *size* wide stays _SLOT_MARGIN inside
        its outline (round, or square with Base shape)."""
        share = _MINIATURE_TAB_SHARE_WITH_PETS if pets else _MINIATURE_TAB_SHARE

        def slot_length(item: _Placed | None, pet: bool, tab_share: float, default: float) -> float:
            if item is None or item.piece.ground is None:
                return default
            return min(self.standard_tab(size, pet), item.width, tab_share * size)

        slots = [(1 / 2, 1 / 2 if not pets else 2 / 3,
                  slot_length(character, False, share, _MINIATURE_HOLE_LENGTH))]
        pet_columns = [_LEFT_HOLE_CX_FRACTION, _RIGHT_HOLE_CX_FRACTION] if len(pets) == 2 else [_RIGHT_HOLE_CX_FRACTION]
        for pet, cx in zip(pets, pet_columns):
            slots.append((cx, _PET_HOLE_CY_FRACTION, slot_length(pet, True, _PET_TAB_SHARE, _PET_HOLE_LENGTH)))
        radius = size / 2 - _SLOT_MARGIN
        for cx, cy, length in slots:
            # corners of the slot, from the center of the base
            for dx in (-length / 2, length / 2):
                for dy in (-self.thickness / 2, self.thickness / 2):
                    x, y = (cx - 1 / 2) * size + dx, (cy - 1 / 2) * size + dy
                    inside = max(abs(x), abs(y)) <= radius if self.Base_shape == "square" else math.hypot(x, y) <= radius
                    if not inside:
                        return False
        return True

    def mm_per_meter(self) -> float:
        """Millimeters one real-world meter measures at the chosen scale."""
        return self.eye_height() / EYE_HEIGHT

    def _load_resource(self, kind: str, value: str | None, target_height: float = 0.0) -> _Placed | None:
        """Like :meth:`_load`, for the drawing *value* of *kind* (see :func:`resolve_resource`)."""
        found = resolve_resource(kind, value)
        return self._load(*found, target_height) if found else None

    def _load(
        self,
        folder: pathlib.Path,
        name: str,
        target_height: float = 0.0,
    ) -> _Placed | None:
        """Return the resource named *name* in *folder* ready to place, or
        None if unset. *target_height* forces that height [mm] (used for the
        base); otherwise artwork with a scale line is resized to the chosen
        game scale and artwork without one keeps its native size."""
        path = resource_path(folder, name)
        if path is None:
            return None
        piece = load_svg_piece(path)
        scale = 1.0
        if target_height:
            scale = target_height / piece.height if piece.height else 1.0
        elif piece.drawn_mm_per_m:
            scale = self.mm_per_meter() / piece.drawn_mm_per_m
        return _Placed(piece, scale)

    def scale_label(self) -> str:
        """The game scale as engraved on the board, e.g. "28 mm"."""
        return f"{self.eye_height():g} mm"

    def eye_height(self) -> float:
        """The chosen game scale: height of a human's eyes [mm]."""
        return self.Scale_custom if self.Scale == CUSTOM_SCALE else SCALES[self.Scale][0]

    def standard_tab(self, base_width: float | None, pet: bool = False) -> float:
        """Standard width of a generated tab at the chosen scale [mm]."""
        width = round(_TAB_SCALE_SHARE * self.eye_height() * 2) / 2
        if pet:
            return width * _PET_TAB_FACTOR
        return width * _LARGE_TAB_FACTOR if base_width is not None and base_width >= _LARGE_BASE else width

    def _size_tab(self, item: _Placed, base_width: float | None, tab_share: float, foot_share: float,
                  pet: bool = False) -> bool:
        """Give *item* the standard tab of the scale, hanging from the middle
        of its ground line. The tab only gets narrower where the base or the
        piece itself cannot carry it. Returns False when its feet do not fit
        on a base *base_width* wide."""
        ground = item.piece.ground
        if ground is None:
            return True
        item.lift = max(0.0, self.thickness - ground[2] * item.scale)
        item.tab = min(self.standard_tab(base_width, pet), item.width)
        if base_width is None:
            return True
        item.tab = min(item.tab, tab_share * base_width)
        return item.footprint <= foot_share * base_width

    def _draw_tab(self, item: _Placed) -> None:
        """Close the outline left open along the ground line with a tab one
        material thickness deep, centered on the line. A tab wider than the
        feet reaches out sideways at ground level, where the base hides it.
        The tab is drawn ``burn`` wider on each side and its hole ``burn``
        narrower, so both end up the same real size."""
        ground = item.piece.ground
        if ground is None:
            return
        left, right, y = (v * item.scale for v in ground)
        center = (left + right) / 2
        half = item.tab / 2 + self.burn
        ctx = cast(Context, self.ctx)
        self.set_source_color(Color.OUTER_CUT)
        ctx.move_to(left, y)
        for x, dy in ((center - half, 0.0), (center - half, -self.thickness),
                      (center + half, -self.thickness), (center + half, 0.0), (right, 0.0)):
            ctx.line_to(x, y + dy)
        ctx.stroke()

    def _draw_at(self, item: _Placed, x: float, y: float = 0.0, color: list[float] | None = None) -> None:
        with self.saved_context():
            ctx = cast(Context, self.ctx)
            ctx.translate(x, y + item.lift)
            with self.saved_context():
                if item.scale != 1.0:
                    ctx.scale(item.scale, item.scale)
                draw_piece(self, item.piece, color=color, technical=self.Show_technical_lines,
                           fill_outline=self._fill_outline())
            self._draw_tab(item)

    def _rounded_rect(self, w: float, h: float, r: float) -> None:
        """Draw a rounded rectangle starting from the bottom-left corner,
        same turtle-walk approach as the Label generator's outer perimeter."""
        r = max(0.0, min(r, w / 2.0, h / 2.0))
        self.moveTo(r, 0)
        self.polyline(
            w - 2 * r, (90, r),
            h - 2 * r, (90, r),
            w - 2 * r, (90, r),
            h - 2 * r, (90, r),
        )

    def fileName(self) -> str:
        """Name of the downloaded file: the main character (or the pets) and the date."""
        subject = self._default_label().split("\n")[0]
        slug = file_slug(subject)
        creation_date = self.metadata["creation_date"]
        date = creation_date.strftime("%Y-%m-%d") if isinstance(creation_date, datetime.datetime) else ""
        return "-".join(part for part in (slug, date) if part) or super().fileName()

    def _default_label(self) -> str:
        """Auto-generate a caption from the selected character/pet names,
        e.g. "Dragon with Deer" or "Dragon with Deer and Barrel"."""
        return _compose_label(self.Character_resource, self.Pet_resource, self.Pet2_resource,
                              self.translations.gettext)

    # Every text of the board (caption, date, scale labels) is a filled area:
    # the laser fills the letters. Only the lines of the scale bar are etched.
    TEXT_COLOR = Color.SOLID_FILL

    def _fill_outline(self) -> list[float] | None:
        """Color of the second, outline-only copy of the black areas (None: no copy)."""
        return list(Color.ETCHING) if self.Fill_outline else None

    # Margin between the outer cut border and every other piece [mm].
    OUTER_BORDER_MARGIN = 5.0
    # Date stamp: height of its text, and distance above the bottom of the outer cut border [mm].
    DATE_SIZE = 3.0
    DATE_INSET = 1.0
    # Space between the top of the outer cut border and the highest letter of the caption [mm].
    CAPTION_TOP_MARGIN = 2.5
    # Scale bar: height of its end ticks as a share of DATE_SIZE, and space
    # before its label [mm]. Its text is DATE_SIZE high, DATE_INSET from the border.
    SCALE_BAR_TICK = 0.65
    SCALE_BAR_LABEL_GAP = 1.0

    def _text_width(self, text: str, size: float) -> float:
        """Estimated width of *text* at font *size*, as Context.text_extents does."""
        return 0.6 * size * len(text)

    def _caption_width(self, text: str, size: float) -> float:
        """Width of a caption line in the caption font [mm], estimated without its file."""
        width = text_advance(text, self.Font_font, size)
        return width if width is not None else self._text_width(text, size)

    # The text drawing raises each line by this fraction of its size above the
    # bottom of its line box (boxes/drawing.py, cap-height centering).
    TEXT_BASELINE_LIFT = 0.14

    def _caption_ink(self, lines: list[str], sizes: list[float], gap: float) -> tuple[float, float] | None:
        """Bottom and top of the letters of the caption, from the point
        draw_text_block grows it from (valign bottom), upward positive [mm].

        None when the font gives no outlines (a generic font): the caption then
        keeps its whole line boxes.
        """
        total = sum(sizes) + gap * (len(lines) - 1)
        top = total
        bottom_ink: float | None = None
        top_ink: float | None = None
        for line, size in zip(lines, sizes):
            baseline = top - size + self.TEXT_BASELINE_LIFT * size
            extent = text_ink_extent(line, self.Font_font, size) if line.strip() else None
            if line.strip() and extent is None:
                return None
            if extent is not None:
                low, high = baseline + extent[0], baseline + extent[1]
                bottom_ink = low if bottom_ink is None else min(bottom_ink, low)
                top_ink = high if top_ink is None else max(top_ink, high)
            top -= size + gap
        if bottom_ink is None or top_ink is None:
            return None
        return bottom_ink, top_ink

    def scale_bar_extent(self, length: float, label: str) -> float:
        """Length of a scale bar and its label, end to end [mm]."""
        return length + self.SCALE_BAR_LABEL_GAP + self._text_width(label, self.DATE_SIZE)

    def scale_bar(self, available: float) -> tuple[float, str] | None:
        """``(length [mm], label)`` of the scale bar to draw, or None.

        In auto mode, the longest bar that fits with its label in
        *available* millimeters is kept.
        """
        if self.Scale_bar == "none":
            return None
        choices = list(SCALE_BARS) if self.Scale_bar == "auto" else [self.Scale_bar]
        for name in choices:
            meters, label = SCALE_BARS[name]
            length = meters * self.mm_per_meter()
            if self.Scale_bar != "auto" or self.scale_bar_extent(length, label) <= available:
                return length, label
        return None

    def draw_scale_bar(self, x: float, y: float, length: float, label: str) -> None:
        """Bar with an end tick on each side, its bottom at *y*, label on its right.

        Drawn horizontally in the current coordinate system: rotate it first
        for a vertical bar.
        """
        tick = self.SCALE_BAR_TICK * self.DATE_SIZE
        with self.saved_context():
            self.set_source_color(Color.ETCHING)
            self.moveTo(x, y + tick, -90)
            self.polyline(tick, 90, length, 90, tick)
            # Stroke while the etching color is still set.
            cast(Context, self.ctx).stroke()
        self.text(label, x + length + self.SCALE_BAR_LABEL_GAP, y, align="bottom left",
                  fontsize=self.DATE_SIZE, color=self.TEXT_COLOR,
                          outline_color=self._fill_outline())

    # Artist gallery: how many characters and pets it shows, and the width of its rows [mm].
    GALLERY_CHARACTERS = 6
    GALLERY_PETS = 4
    GALLERY_ROW_WIDTH = 150.0

    def render_gallery(self) -> None:
        """A random patchwork of the characters and pets of the chosen artist."""
        picks: list[_Placed] = []
        for kind, count in (("character", self.GALLERY_CHARACTERS), ("pet", self.GALLERY_PETS)):
            folder = kind_folders(kind).get(self.Artist)
            if folder is None:
                continue
            values = namespaced_resources({self.Artist: folder})
            for value in random.sample(values, min(count, len(values))):
                item = self._load_resource(kind, value)
                if item is None:
                    continue
                # The standard tab of the scale, as without a base.
                if kind == "pet":
                    self._size_tab(item, None, _PET_TAB_SHARE, _PET_FOOT_SHARE, pet=True)
                else:
                    self._size_tab(item, None, _MINIATURE_TAB_SHARE, _MINIATURE_FOOT_SHARE)
                picks.append(item)
        random.shuffle(picks)
        if not picks:
            raise ValueError(f"The artist {self.Artist!r} has no character or pet")
        # Rows from the bottom up, each as high as its tallest piece.
        x = y = row_height = 0.0
        for item in picks:
            if x and x + item.width > self.GALLERY_ROW_WIDTH:
                x, y, row_height = 0.0, y + row_height + self.gap, 0.0
            self._draw_at(item, x, y)
            x += item.width + self.gap
            row_height = max(row_height, item.height)

    def render(self) -> None:
        if self.Artist_gallery:
            self.render_gallery()
            return
        character = self._load_resource("character", self.Character_resource)
        pets = [p for p in (self._load_resource("pet", self.Pet_resource),
                             self._load_resource("pet", self.Pet2_resource)) if p is not None]
        base_size = self.auto_base_size(character, pets) if self.Base_auto_size else self.base_height()
        base = self._load_resource("base", self.Base_resource, base_size)
        square = base is not None and self.Base_shape == "square"
        if base is not None and square:
            base.piece = _without_outline(base.piece)

        if base is None and character is None and not pets:
            raise ValueError("No character, pet or base resource available -- add svg files under the artists folder")

        base_width = base.width if base is not None else None
        fits = True
        if character is not None:
            share = _MINIATURE_TAB_SHARE_WITH_PETS if pets else _MINIATURE_TAB_SHARE
            fits = self._size_tab(character, base_width, share, _MINIATURE_FOOT_SHARE)
        for pet in pets:
            fits = self._size_tab(pet, base_width, _PET_TAB_SHARE, _PET_FOOT_SHARE, pet=True) and fits

        x_cursor = 0.0
        bbox: list[float] | None = None  # [min_x, min_y, max_x, max_y]

        def draw_and_track(item: _Placed, x: float, y: float = 0.0, color: list[float] | None = None) -> None:
            nonlocal bbox
            self._draw_at(item, x, y, color)
            x0, y0, x1, y1 = x, y, x + item.width, y + item.height
            if bbox is None:
                bbox = [x0, y0, x1, y1]
            else:
                bbox[0] = min(bbox[0], x0)
                bbox[1] = min(bbox[1], y0)
                bbox[2] = max(bbox[2], x1)
                bbox[3] = max(bbox[3], y1)

        if character is not None:
            draw_and_track(character, x_cursor)
            x_cursor += character.width + self.gap

        if len(pets) == 2 and base is None:
            # Both pets get their own column, stacked one above the other.
            pet1, pet2 = pets
            draw_and_track(pet1, x_cursor, 0.0)
            draw_and_track(pet2, x_cursor, pet1.height + self.gap)
            x_cursor += max(pet1.width, pet2.width) + self.gap

        if base is not None:
            # A base too small for the feet standing on it is drawn in the
            # error color instead of its own.
            draw_and_track(base, x_cursor, color=None if fits else Color.ERROR)
            if square:
                with self.saved_context():
                    ctx = cast(Context, self.ctx)
                    self.set_source_color(Color.OUTER_CUT if fits else Color.ERROR)
                    ctx.rectangle(x_cursor, 0.0, base.width, base.height)
                    ctx.stroke()
            # Peg holes stay full material thickness wide even when
            # --Base_size scales the artwork, so they are drawn outside
            # the scaled context, at the piece's scaled size. A piece with a
            # generated tab gets a hole of that tab's width, any other the
            # fixed legacy length.
            scaled_piece = SimpleNamespace(width=base.width, height=base.height)
            miniature_length = character.tab if character is not None and character.tab else _MINIATURE_HOLE_LENGTH
            pet_lengths = [pet.tab or _PET_HOLE_LENGTH for pet in pets] + [_PET_HOLE_LENGTH] * 2
            with self.saved_context():
                ctx = cast(Context, self.ctx)
                ctx.translate(x_cursor, 0)
                _draw_base_holes(self, scaled_piece, len(pets), miniature_length,
                                 (pet_lengths[0], pet_lengths[1]))

            if len(pets) == 1:
                # A single pet shares the base's column, stacked above it.
                draw_and_track(pets[0], x_cursor, base.height + self.gap)

            if len(pets) == 2:
                # With a base, both pets sit above it side by side instead
                # of stacked -- otherwise the stack would tower over the base.
                pet1, pet2 = pets
                pet_y = base.height + self.gap
                draw_and_track(pet1, x_cursor, pet_y)
                draw_and_track(pet2, x_cursor + pet1.width + self.gap, pet_y)

            x_cursor += base.width + self.gap
        elif len(pets) == 1:
            # No base to stack on -- the single pet just gets its own column.
            draw_and_track(pets[0], x_cursor, 0.0)

        # Caption band reserved above every piece drawn -- the outer cut
        # border below is grown to include it, so the label ends up inside
        # the final square instead of floating outside it. --Auto_label
        # forces the auto-generated text regardless of what is in the box,
        # so it can't go stale once character/pet change. Multi-line sizing
        # (secondary lines smaller, minimal gap) is TextSettings/
        # FontSettings' shared job, not this generator's -- see
        # draw_text_block()/measure_text_block().
        raw_label = self._default_label() if self.Auto_label else None
        lines, sizes, gap, text_height = measure_text_block(self, text_override=raw_label)
        label_padding = 0.3 * self.Font_size if text_height else 0.0  # breathing room top/bottom
        label_height = text_height + 2 * label_padding
        # The band fits the letters themselves when the font file gives them:
        # label_padding between the pieces and the lowest letter, and only
        # CAPTION_TOP_MARGIN between the highest one and the border.
        label_base = label_padding  # where the text block grows from, above the pieces
        ink = self._caption_ink(lines, sizes, gap) if text_height else None
        if ink is not None:
            label_base = label_padding - ink[0]
            label_height = label_base + ink[1] - (self.OUTER_BORDER_MARGIN - self.CAPTION_TOP_MARGIN)

        assert bbox is not None
        min_x, min_y, max_x, max_y = bbox
        # A caption wider than the pieces (a character alone, no base) widens
        # the board around its middle, so the text stays inside the border.
        text_width = max((self._caption_width(line, size) for line, size in zip(lines, sizes)), default=0.0)
        if text_width > max_x - min_x:
            grow = (text_width - (max_x - min_x)) / 2
            min_x, max_x = min_x - grow, max_x + grow
        top_y = max_y + label_height
        margin = self.OUTER_BORDER_MARGIN
        radius = self.Board_corner_radius
        with self.saved_context():
            ctx = cast(Context, self.ctx)
            self.set_source_color(Color.OUTER_CUT)
            ctx.translate(min_x - margin, min_y - margin)
            self._rounded_rect((max_x - min_x) + 2 * margin, (top_y - min_y) + 2 * margin, radius)
            ctx.stroke()

        if label_height:
            # Grows upward from here regardless of --Text_align's vertical
            # half: this band is sized to fit the text exactly, so there is
            # no slack to align within -- only the horizontal half matters.
            draw_text_block(self, (min_x + max_x) / 2, max_y + label_base,
                             color=self.TEXT_COLOR, text_override=raw_label, valign_override="bottom",
                             outline_color=self._fill_outline())

        # Small date stamp, in the font of the caption, centered just above
        # the bottom of the outer cut border (below every piece: they keep
        # the whole margin). set_font is set again since it isn't part of
        # the save/restore state.
        ctx = cast(Context, self.ctx)
        ctx.set_font(self.Font_font, bold=self.Font_bold, italic=self.Font_italic,
                     as_path=self.Font_font_as_path)
        self.text(
            self.dateStamp(),
            x=(min_x + max_x) / 2,
            y=min_y - margin + self.DATE_INSET,
            align="bottom center",
            fontsize=self.DATE_SIZE,
            color=self.TEXT_COLOR,
            outline_color=self._fill_outline(),
        )
        # Vertical scale bar in the left margin, centered on the board's
        # height, read from bottom to top. Its ticks and label point to the
        # border and stay DATE_INSET away from it, like the date. Rotated a
        # quarter turn, the bar's "up" points to the left.
        board_height = (top_y - min_y) + 2 * margin
        bar = self.scale_bar(board_height - 2 * radius)
        if bar is not None:
            length, label = bar
            x = min_x - margin + self.DATE_INSET + self.SCALE_BAR_TICK * self.DATE_SIZE
            y = (min_y + top_y - self.scale_bar_extent(length, label)) / 2
            with self.saved_context():
                self.moveTo(x, y, 90)
                self.draw_scale_bar(0.0, 0.0, length, label)
        # Game scale in the right margin, centered on the board's height and
        # read from bottom to top like the scale bar: its baseline faces the
        # border, DATE_INSET away from it.
        if self.Scale_label:
            x = max_x + margin - self.DATE_INSET
            with self.saved_context():
                self.moveTo(x, (min_y + top_y) / 2, 90)
                self.text(self.scale_label(), 0.0, 0.0, align="bottom center",
                          fontsize=self.DATE_SIZE, color=self.TEXT_COLOR,
                          outline_color=self._fill_outline())
