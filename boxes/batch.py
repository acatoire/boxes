# Copyright (C) 2013-2026 Florian Festi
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
"""Lay several rendered svg files out on laser plates, in one svg.

Each file (a "card", e.g. one miniature board) is kept whole: its drawing is
moved, and turned a quarter turn when that packs better, never cut. Plates
are placed side by side, each framed in the annotation color (never sent to
the laser).
"""
from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from rectpack import newPacker

from boxes.Color import Color

SVG_NS = "http://www.w3.org/2000/svg"
PLATE_GAP = 10.0  # between two plates in the file [mm]


@dataclass
class Card:
    """One rendered svg: its content and its size in mm."""
    elements: list[ET.Element]
    x0: float
    y0: float
    width: float
    height: float


def parse_card(svg: bytes | str) -> Card:
    """The drawing of a svg made by Boxes.py, with its viewBox (in mm)."""
    root = ET.fromstring(svg)
    view_box = root.get("viewBox")
    if not view_box:
        raise ValueError("svg without viewBox")
    x0, y0, width, height = (float(v) for v in view_box.replace(",", " ").split())
    drawing = [e for e in root if e.tag in (f"{{{SVG_NS}}}g", f"{{{SVG_NS}}}path")]
    return Card(drawing, x0, y0, width, height)


def _prefix_ids(element: ET.Element, prefix: str) -> None:
    """Ids stay unique once the files are merged."""
    for e in element.iter():
        if "id" in e.attrib:
            e.set("id", prefix + e.attrib["id"])


def _rgb(color: list[float] | tuple[float, ...]) -> str:
    return "rgb({})".format(",".join(str(round(c * 255)) for c in color[:3]))


def pack_batch(svgs: list[bytes | str], plate_width: float, plate_height: float,
               spacing: float = 2.0) -> str:
    """One svg with every card laid out on as few plates as needed.

    *spacing* [mm] is kept between two cards, half of it along the plate border.
    Raises ValueError when a card is larger than a plate.
    """
    if not svgs:
        raise ValueError("no card to lay out")
    if plate_width <= 0 or plate_height <= 0:
        raise ValueError("plate size must be positive")
    cards = [parse_card(svg) for svg in svgs]
    # Each card is packed with half the spacing around it: the spacing stays
    # between two cards, and half of it along the plate border.
    half = spacing / 2
    for number, card in enumerate(cards, 1):
        w, h = card.width + spacing, card.height + spacing
        if not ((w <= plate_width and h <= plate_height) or (h <= plate_width and w <= plate_height)):
            raise ValueError(f"card {number} ({card.width:.0f} x {card.height:.0f} mm) "
                             f"is larger than the plate ({plate_width:.0f} x {plate_height:.0f} mm)")

    packer = newPacker(rotation=True)
    for index, card in enumerate(cards):
        packer.add_rect(card.width + spacing, card.height + spacing, index)
    packer.add_bin(plate_width, plate_height, count=float("inf"))
    packer.pack()

    placed: list[tuple[int, float, float, bool]] = []  # plate, x, y, turned
    order: list[int] = []
    for plate, abin in enumerate(packer):
        for rect in abin:
            card = cards[rect.rid]
            turned = not math.isclose(rect.width, card.width + spacing, abs_tol=1e-6)
            placed.append((plate, rect.x + half, rect.y + half, turned))
            order.append(rect.rid)
    plates = max(p for p, *_ in placed) + 1

    total_width = plates * plate_width + (plates - 1) * PLATE_GAP
    svg = ET.Element(f"{{{SVG_NS}}}svg", {
        "width": f"{total_width:.2f}mm", "height": f"{plate_height:.2f}mm",
        "viewBox": f"0.0 0.0 {total_width:.2f} {plate_height:.2f}",
    })
    ET.SubElement(svg, f"{{{SVG_NS}}}title").text = "Batch"
    for plate in range(plates):
        ET.SubElement(svg, f"{{{SVG_NS}}}rect", {
            "id": f"plate-{plate + 1}",
            "x": f"{plate * (plate_width + PLATE_GAP):.2f}", "y": "0",
            "width": f"{plate_width:.2f}", "height": f"{plate_height:.2f}",
            "fill": "none", "stroke": _rgb(Color.ANNOTATIONS), "stroke-width": "0.2",
        })
    for (plate, x, y, turned), index in zip(placed, order):
        card = cards[index]
        x += plate * (plate_width + PLATE_GAP)
        if turned:
            # A quarter turn clockwise: (u, v) -> (-v, u), then back into place.
            transform = (f"translate({x + card.height:.3f} {y:.3f}) rotate(90) "
                         f"translate({-card.x0:.3f} {-card.y0:.3f})")
        else:
            transform = f"translate({x - card.x0:.3f} {y - card.y0:.3f})"
        group = ET.SubElement(svg, f"{{{SVG_NS}}}g", {"id": f"card-{index + 1}", "transform": transform})
        for element in card.elements:
            _prefix_ids(element, f"c{index + 1}-")
            group.append(element)
    ET.register_namespace("", SVG_NS)
    return ET.tostring(svg, encoding="unicode", xml_declaration=True)
