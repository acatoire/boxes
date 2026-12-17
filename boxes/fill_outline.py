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

"""Outline of the solid-fill areas of a drawing, wide parts only.

The laser fills the solid-fill (black) areas; a line traced along their
border gives them a clean edge. On a thin black line, though, the two
borders are closer than the beam is wide: tracing them burns the line two
more times. :func:`outline_solid_fill` therefore traces only the border of
the parts at least *min_width* wide (a morphological opening of the black
area) and leaves thin lines to the fill alone.

It works on the finished drawing (every path and every text of the surface,
before it is written), so any generator gets it from
:class:`boxes.settings.fill_outline_settings.FillOutlineSettings` with one
``addSettingsArgs`` call.
"""
from __future__ import annotations

from typing import Any

from affine import Affine
from shapely.geometry import LineString, MultiLineString, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union
from svgpathtools import parse_path

from boxes.fontmanager import text_to_svg_path

# Largest distance between a curve and the straight segments replacing it [mm].
FLATNESS = 0.01
# The text drawing lowers every line by this fraction of its size (drawing.py).
_TEXT_SHIFT = 0.14


def _same_color(a: Any, b: Any) -> bool:
    return all(abs(float(x) - float(y)) < 1e-6 for x, y in zip(a, b))


def _bezier_points(p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float],
                   p3: tuple[float, float]) -> list[tuple[float, float]]:
    """Points along a cubic Bézier (without its start), dense enough for FLATNESS."""
    hull = sum(abs(complex(*b) - complex(*a)) for a, b in ((p0, p1), (p1, p2), (p2, p3)))
    steps = max(2, min(200, int(hull / (10 * FLATNESS)) + 2))
    points = []
    for i in range(1, steps + 1):
        t = i / steps
        u = 1 - t
        points.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                       u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return points


def _even_odd(rings: list[list[tuple[float, float]]]) -> BaseGeometry | None:
    """Area of closed *rings* filled with the even-odd rule, like an svg path."""
    areas: list[BaseGeometry] = []
    for ring in rings:
        if len(ring) < 3:
            continue
        polygon = Polygon(ring).buffer(0)
        if not polygon.is_empty:
            areas.append(polygon)
    # Pairwise, as a tree: each step works on small shapes, not on a growing one.
    while len(areas) > 1:
        areas = [areas[i].symmetric_difference(areas[i + 1]) if i + 1 < len(areas) else areas[i]
                 for i in range(0, len(areas), 2)]
    return areas[0] if areas else None


def _path_rings(commands: list[list[Any]]) -> list[list[tuple[float, float]]]:
    """The subpaths of a path of the surface as point lists (curves flattened)."""
    rings: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    for c in commands:
        code = c[0]
        if code == "M":
            if current:
                rings.append(current)
            current = [(c[1], c[2])]
        elif code == "L":
            current.append((c[1], c[2]))
        elif code == "C" and current:
            # stored as ("C", x3, y3, x1, y1, x2, y2): destination first
            current.extend(_bezier_points(current[-1], (c[3], c[4]), (c[5], c[6]), (c[1], c[2])))
    if current:
        rings.append(current)
    return rings


def _text_area(command: list[Any]) -> BaseGeometry | None:
    """Area covered by the letters of a text command, or None (no font file)."""
    _, _, _, m, text, params = command
    font = params["ff"][0]
    size = params["fs"]
    if not params.get("font_as_path", True):
        return None
    d = text_to_svg_path(text, font, size, align=params.get("align", "left"))
    if not d:
        return None
    # The glyphs are in the text's own frame, y downward; drawing.py places
    # them with the matrix of the command, flipped, then lowered.
    matrix = m @ Affine.scale(1, -1) @ Affine.translation(0, -_TEXT_SHIFT * size)
    rings: list[list[tuple[float, float]]] = []
    for sub in parse_path(d).continuous_subpaths():
        length = sub.length()
        if length <= 0:
            continue
        steps = max(8, int(length / (4 * FLATNESS)))
        rings.append([matrix @ (sub.point(i / steps).real, sub.point(i / steps).imag) for i in range(steps)])
    return _even_odd(rings)


def solid_fill_areas(surface: Any, fill_rgb: Any) -> tuple[BaseGeometry | None, BaseGeometry | None]:
    """(drawing, texts): the area the laser fills on *surface*, every path and
    every text drawn in *fill_rgb*, apart."""
    drawing: list[BaseGeometry] = []
    texts: list[BaseGeometry] = []
    for part in surface.parts:
        for path in part.pathes:
            # A text carries its own color; the path holding it, the pen's.
            for command in path.path:
                if command[0] == "T" and _same_color(command[5].get("rgb", ()), fill_rgb):
                    area = _text_area(command)
                    if area is not None:
                        texts.append(area)
            if not _same_color(path.params.get("rgb", ()), fill_rgb):
                continue
            shapes = _even_odd(_path_rings([c for c in path.path if c[0] != "T"]))
            if shapes is not None:
                drawing.append(shapes)
    return (unary_union(drawing) if drawing else None), (unary_union(texts) if texts else None)


def solid_fill_area(surface: Any, fill_rgb: Any) -> BaseGeometry | None:
    """Area the laser fills on *surface*: every path and text drawn in *fill_rgb*."""
    areas = [a for a in solid_fill_areas(surface, fill_rgb) if a is not None]
    return unary_union(areas) if areas else None


def cut_lines(surface: Any, cut_colors: list[Any]) -> BaseGeometry | None:
    """Every line of *surface* drawn in one of *cut_colors*."""
    lines = [LineString(ring) for part in surface.parts for path in part.pathes
             if any(_same_color(path.params.get("rgb", ()), color) for color in cut_colors)
             for ring in _path_rings([c for c in path.path if c[0] != "T"]) if len(ring) > 1]
    return unary_union(lines) if lines else None


def silhouette_edge(area: BaseGeometry, min_width: float = 0.0) -> BaseGeometry:
    """Outer edge of *area*: the border of its shapes with every hole filled.

    The outer line of a drawing encloses its details, so only the outside of
    that line is left, whatever its width. A shape still thinner than
    *min_width* once filled (a lone thin stroke, a blade of grass) has no
    inside: its outer edge would be both sides of the line, it is left out.
    """
    polygons = getattr(area, "geoms", [area])
    filled = [Polygon(p.exterior) for p in polygons if isinstance(p, Polygon)]
    radius = min_width / 2 - FLATNESS
    if radius > 0:
        filled = [p for p in filled if not p.buffer(-radius).is_empty]
    return unary_union(filled).boundary


def wide_outline(area: BaseGeometry, min_width: float, forced: BaseGeometry | None = None,
                 avoid: BaseGeometry | None = None) -> list[list[tuple[float, float]]]:
    """Border of *area* where it is at least *min_width* wide, as polylines.

    The opening (shrink then grow by half the width) keeps the parts at least
    *min_width* wide; the original border is kept where it lies along them, so
    corners stay sharp. The border is also kept along *forced* (e.g. a
    :func:`silhouette_edge`) whatever the width, and never within half the
    width of *avoid* (the cut lines: the cut already makes that edge, a line
    on it would burn it twice). Pieces shorter than the width are dropped.
    """
    # A hair under half the width, so an area exactly min_width wide is kept.
    radius = max(0.0, min_width / 2 - FLATNESS)
    border = area.boundary
    if radius > 0:
        keep = area.buffer(-radius).buffer(radius).buffer(radius)
        if forced is not None and not forced.is_empty:
            keep = keep.union(forced.buffer(FLATNESS))
        if keep.is_empty:
            return []
        border = border.intersection(keep)
    if avoid is not None and not avoid.is_empty:
        border = border.difference(avoid.buffer(max(radius, 2 * FLATNESS)))
    lines = border.geoms if isinstance(border, MultiLineString) else [border]
    merged = unary_union([line for line in lines if isinstance(line, LineString)])
    pieces = merged.geoms if isinstance(merged, MultiLineString) else [merged]
    polylines = []
    for piece in pieces:
        if not isinstance(piece, LineString) or piece.length < max(min_width, 2 * FLATNESS):
            continue
        polylines.append([(x, y) for x, y in piece.simplify(FLATNESS / 2).coords])
    return polylines


def outline_solid_fill(surface: Any, fill_rgb: Any, outline_rgb: Any, min_width: float,
                       outer_edge_drawing: bool = False, outer_edge_text: bool = False,
                       cut_colors: list[Any] | None = None) -> int:
    """Trace in *outline_rgb* the border of the solid-fill areas of *surface*
    that are at least *min_width* wide [mm], and the outer edge (see
    :func:`silhouette_edge`) of the drawings and of the texts whatever its
    width, when asked. Nothing is traced along a line of *cut_colors*.
    Returns how many lines were added.

    Call it once the drawing is complete, before the surface is written
    (``Boxes.close()`` does it for :class:`FillOutlineSettings`).
    """
    drawing, texts = solid_fill_areas(surface, fill_rgb)
    parts = [a for a in (drawing, texts) if a is not None]
    if not parts:
        return 0
    area = unary_union(parts)
    if area.is_empty:
        return 0
    forced = [silhouette_edge(a, min_width) for a, wanted in ((drawing, outer_edge_drawing), (texts, outer_edge_text))
              if wanted and a is not None]
    polylines = wide_outline(area, min_width, unary_union(forced) if forced else None,
                             cut_lines(surface, cut_colors or []))
    if not polylines:
        return 0
    line_width = next((path.params.get("lw", 0.0) for part in surface.parts for path in part.pathes
                       if _same_color(path.params.get("rgb", ()), fill_rgb)), 0.0)
    part = surface.new_part("fill-outline")
    params = {"rgb": tuple(outline_rgb), "lw": line_width}
    for points in polylines:
        part.append("M", *points[0])
        for point in points[1:]:
            part.append("L", *point)
        part.stroke(**params)
    return len(polylines)
