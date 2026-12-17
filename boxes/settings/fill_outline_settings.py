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

"""FillOutlineSettings – outline the solid-fill areas, in any generator.

Usage::

    class MyGenerator(Boxes):
        def __init__(self) -> None:
            Boxes.__init__(self)
            self.addSettingsArgs(FillOutlineSettings, enabled=True)

Nothing else: ``Boxes.close()`` traces the border of every solid-fill
(black) area at least ``FillOutline_min_width`` wide in the etching color,
texts included, when ``FillOutline_enabled`` is on, and with
``FillOutline_force_outer_edge_drawing`` / ``_text`` the outer edge of the
drawings / texts whatever its width, and with ``FillOutline_thin_lines``
the thinner black lines of the drawings become one centerline, never along a cut line (see
:mod:`boxes.fill_outline`).
"""
from __future__ import annotations

import argparse

from boxes import boolarg
from boxes.args import FloatStepper
from boxes.edges import Settings


class FillOutlineSettings(Settings):
    """Fill Outline Settings

    Traces the border of the solid-fill (black) areas in the etching color.

     * enabled   : False : Outline the black areas
     * min_width : 0.4   : Only black areas at least this wide are outlined [mm]
     * force_outer_edge_drawing : True : Always trace the outer edge of the drawings
     * force_outer_edge_text : True : Always trace the outer edge of the texts
     * thin_lines : True : Replace the thin black lines of the drawings by one line
    """

    absolute_params: dict = {
        "enabled": False,
        "min_width": 0.4,
        "force_outer_edge_drawing": True,
        "force_outer_edge_text": True,
        "thin_lines": True,
    }
    relative_params: dict = {}

    @classmethod
    def parserArguments(cls, parser: argparse.ArgumentParser,
                        prefix: str | None = None, **defaults: object) -> None:
        """Register the arguments in a *Fill Outline Settings* group."""
        prefix = prefix or "FillOutline"
        group = parser.add_argument_group("Fill Outline Settings")
        group.prefix = prefix  # type: ignore[attr-defined]
        group.add_argument(
            f"--{prefix}_enabled", action="store", type=boolarg,
            default=bool(defaults.get("enabled", cls.absolute_params["enabled"])),
            help="Trace the border of the black (solid fill) areas, artwork and texts, in blue "
                 "(etching): a layer of its own in the laser software, for a clean edge")
        group.add_argument(
            f"--{prefix}_min_width", action="store", type=FloatStepper(0.05),
            default=float(defaults.get("min_width", cls.absolute_params["min_width"])),  # type: ignore[arg-type]
            help="Only black areas at least this wide get the border [mm]: the two edges of a "
                 "thinner line are closer than the laser beam, tracing them would burn it")
        group.add_argument(
            f"--{prefix}_force_outer_edge_drawing", action="store", type=boolarg,
            default=bool(defaults.get("force_outer_edge_drawing",
                                      cls.absolute_params["force_outer_edge_drawing"])),
            help="Always trace the outer edge of the drawings, even along a line thinner than "
                 "the minimum width: only its outer side, so the outline of the figure stays clean")
        group.add_argument(
            f"--{prefix}_force_outer_edge_text", action="store", type=boolarg,
            default=bool(defaults.get("force_outer_edge_text",
                                      cls.absolute_params["force_outer_edge_text"])),
            help="Always trace the outer edge of the letters, even where they are thinner than "
                 "the minimum width: only their outer side")
        group.add_argument(
            f"--{prefix}_thin_lines", action="store", type=boolarg,
            default=bool(defaults.get("thin_lines", cls.absolute_params["thin_lines"])),
            help="Replace the black lines of the drawings thinner than the minimum width by one "
                 "blue line along their middle: too thin to be outlined, they are traced once")

    def __init__(self, thickness: float, relative: bool = True, **kw: object) -> None:
        self.values: dict = {}
        self.thickness = thickness
