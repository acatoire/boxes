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

"""Import a pre-drawn svg artwork file (one flat piece) and replay it through
a Boxes generator's drawing context.

The svg files this loads (xTool Creative Space exports) hold every shape as
one top-level ``<path>`` with its own ``transform="matrix(...)"`` and a flat
``fill``/``stroke`` color -- no nested group transforms. Each path is parsed
with svgpathtools and replayed as move_to/line_to/curve_to calls so the
artwork ends up as real cut/etch geometry, going through the same drawing
context as everything else Boxes.py draws. That is what makes it work for
every output format (svg, dxf, lbrn2, ...): the format-specific serialising
happens after this, in the normal Boxes.py pipeline, not here.

Colors are preserved exactly as authored in the source file -- see
:mod:`boxes.generators.miniature.svgscan` for auditing whether those colors
actually match this app's laser-role palette before trusting a new asset.

Technical lines are the exception: a path (or ``<line>``) stroked in one of
the exact oranges of :class:`boxes.Color.Color` is information for the
generator, not artwork. The ground line says where the miniature stands (the
base tab is attached there) and a scale line says how long 10 cm, 50 cm, 1 m
or 2 m is in the drawing. See ``documentation/src/miniature_artwork.rst``.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy
from svgpathtools import Arc, CubicBezier, Line, QuadraticBezier, parse_path

from boxes.Color import Color

SVG_NS = "{http://www.w3.org/2000/svg}"
_TRANSFORM_RE = re.compile(r"(matrix|translate|scale|rotate)\s*\(([^)]*)\)")
_ARC_STEPS = 16
# Geometry this close to the ground line [mm] counts as lying on it.
_GROUND_TOLERANCE = 0.02
# Height above the ground line [artwork units] under which a clipped leftover
# is dropped, and under which the end of an open outline is taken to stand on
# the line.
_SLIVER_HEIGHT = 0.5

Matrix = tuple[float, float, float, float, float, float]
Ops = list[tuple]
_IDENTITY: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


@dataclass
class SvgPiece:
    """One flat piece parsed out of a source svg file, geometry already in mm."""
    width: float
    height: float
    # list of (color, ops); ops are ("M", x, y) / ("L", x, y) / ("C", x1, y1, x2, y2, x3, y3)
    shapes: list[tuple[str, Ops]] = field(default_factory=list)
    # Ground line (x_left, x_right, y): where the miniature stands. The cut
    # outline is left open along it; the generator closes it with the base tab.
    ground: tuple[float, float, float] | None = None
    # Scale line (drawn length [mm], real-world length [m]).
    scale_line: tuple[float, float] | None = None
    # Every technical line as (color, ops), only drawn on request.
    technical: list[tuple[str, Ops]] = field(default_factory=list)

    @property
    def drawn_mm_per_m(self) -> float | None:
        """Millimeters the drawing uses for one real-world meter, if it says so."""
        if self.scale_line is None or self.scale_line[1] <= 0:
            return None
        return self.scale_line[0] / self.scale_line[1]


def _multiply(m: Matrix, n: Matrix) -> Matrix:
    """Matrix of "apply *n* first, then *m*" (svg nesting order)."""
    a, b, c, d, e, f = m
    a2, b2, c2, d2, e2, f2 = n
    return (a * a2 + c * b2, b * a2 + d * b2,
            a * c2 + c * d2, b * c2 + d * d2,
            a * e2 + c * f2 + e, b * e2 + d * f2 + f)


def _parse_transform(transform: str | None) -> Matrix:
    """Combine an svg ``transform`` attribute into one matrix."""
    result = _IDENTITY
    for name, raw in _TRANSFORM_RE.findall(transform or ""):
        v = [float(x) for x in re.split(r"[,\s]+", raw.strip()) if x]
        if name == "matrix" and len(v) == 6:
            m: Matrix = (v[0], v[1], v[2], v[3], v[4], v[5])
        elif name == "translate" and v:
            m = (1.0, 0.0, 0.0, 1.0, v[0], v[1] if len(v) > 1 else 0.0)
        elif name == "scale" and v:
            m = (v[0], 0.0, 0.0, v[1] if len(v) > 1 else v[0], 0.0, 0.0)
        elif name == "rotate" and v:
            cos, sin = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            m = (cos, sin, -sin, cos, 0.0, 0.0)
            if len(v) == 3:
                m = _multiply(_multiply((1.0, 0.0, 0.0, 1.0, v[1], v[2]), m),
                              (1.0, 0.0, 0.0, 1.0, -v[1], -v[2]))
        else:
            continue
        result = _multiply(result, m)
    return result


def _mm(value: str) -> float:
    return float(value.replace("mm", "").strip())


def _paint(elem: ET.Element, name: str) -> str:
    """Value of the *name* paint (fill/stroke): the ``style`` attribute wins
    over the presentation attribute, as in CSS."""
    for declaration in (elem.get("style") or "").split(";"):
        key, _, value = declaration.partition(":")
        if key.strip() == name and value.strip():
            return value.strip()
    return elem.get(name, "")


def element_color(elem: ET.Element) -> str:
    """Color an element is drawn with: its fill, else its stroke, else ""."""
    fill = _paint(elem, "fill")
    color = fill if fill and fill != "none" else _paint(elem, "stroke")
    return "" if color == "none" else color


def _path_d(elem: ET.Element) -> str | None:
    """Path data of a ``<path>`` or ``<line>`` element."""
    if elem.tag == f"{SVG_NS}path":
        return elem.get("d")
    if elem.tag == f"{SVG_NS}line":
        return (f"M{elem.get('x1', '0')},{elem.get('y1', '0')} "
                f"L{elem.get('x2', '0')},{elem.get('y2', '0')}")
    return None


def ops_bbox(ops: Ops) -> tuple[float, float, float, float] | None:
    """Exact (min_x, min_y, max_x, max_y) of one shape's ops."""
    box: list[float] | None = None
    current = 0j

    def grow(x0: float, y0: float, x1: float, y1: float) -> None:
        nonlocal box
        if box is None:
            box = [x0, y0, x1, y1]
        else:
            box[:] = [min(box[0], x0), min(box[1], y0), max(box[2], x1), max(box[3], y1)]

    for op in ops:
        if op[0] == "C":
            end = complex(op[5], op[6])
            x0, x1, y0, y1 = CubicBezier(current, complex(op[1], op[2]), complex(op[3], op[4]), end).bbox()
            grow(x0, y0, x1, y1)
        else:
            end = complex(op[1], op[2])
            grow(end.real, end.imag, end.real, end.imag)
        current = end
    return None if box is None else (box[0], box[1], box[2], box[3])


def _clip_below(ops: Ops, level: float) -> tuple[Ops, list[float]]:
    """Keep only what lies above the horizontal *level* (y-up).

    Returns the clipped ops and the x of every loose end left on the level:
    where the shape was cut, or where it already stopped there. What lies on
    the level itself is dropped too -- the generator redraws that edge.
    """
    kept: Ops = []
    ends: list[float] = []
    current = 0j
    last_kept: complex | None = None

    def on_level(pt: complex) -> bool:
        return abs(pt.imag - level) <= _GROUND_TOLERANCE

    def keep(piece: Line | CubicBezier) -> None:
        nonlocal last_kept
        if last_kept is None or abs(piece.start - last_kept) > 1e-9:
            if last_kept is not None and on_level(last_kept):
                ends.append(last_kept.real)
            if on_level(piece.start):
                ends.append(piece.start.real)
            kept.append(("M", piece.start.real, piece.start.imag))
        if isinstance(piece, Line):
            kept.append(("L", piece.end.real, piece.end.imag))
        else:
            kept.append(("C", piece.control1.real, piece.control1.imag,
                         piece.control2.real, piece.control2.imag, piece.end.real, piece.end.imag))
        last_kept = piece.end

    for op in ops:
        end = complex(op[-2], op[-1])
        if op[0] == "M":
            current = end
            continue
        segment: Line | CubicBezier
        if op[0] == "L":
            segment = Line(current, end)
            y0, y1 = current.imag - level, end.imag - level
            cuts = [y0 / (y0 - y1)] if y0 * y1 < 0 else []
        else:
            segment = CubicBezier(current, complex(op[1], op[2]), complex(op[3], op[4]), end)
            p0, p1, p2, p3 = (pt.imag for pt in (current, segment.control1, segment.control2, end))
            roots = numpy.roots([-p0 + 3 * p1 - 3 * p2 + p3, 3 * p0 - 6 * p1 + 3 * p2, -3 * p0 + 3 * p1, p0 - level])
            cuts = sorted(float(r.real) for r in roots if abs(r.imag) < 1e-9 and 1e-9 < r.real < 1 - 1e-9)
        current = end
        if abs(segment.start - segment.end) < 1e-12:
            continue
        bounds = [0.0, *cuts, 1.0]
        for t0, t1 in zip(bounds, bounds[1:]):
            if t1 - t0 < 1e-9:
                continue
            if segment.point((t0 + t1) / 2).imag > level + _GROUND_TOLERANCE:
                keep(segment if (t0, t1) == (0.0, 1.0) else segment.cropped(t0, t1))
    if last_kept is not None and on_level(last_kept):
        ends.append(last_kept.real)
    return kept, ends


def _drop_slivers(ops: Ops, level: float) -> tuple[Ops, list[float]]:
    """Tidy what clipping left just above *level* (y-up).

    A ground line is rarely drawn exactly where the outline stops. Drawn a
    hair under the top of an old tab, it leaves stubs of that tab a fraction
    of a millimeter tall, which would be cut as stray marks: they are
    dropped. Drawn a hair under the open ends of the outline, it leaves them
    hanging: they are brought down to the level. Returns the ops and the x of
    their loose ends on the level.
    """
    paths: list[Ops] = []
    for op in ops:
        if op[0] == "M" or not paths:
            paths.append([])
        paths[-1].append(op)
    kept: Ops = []
    ends: list[float] = []

    def near(op: tuple) -> bool:
        return op[-1] - level <= _SLIVER_HEIGHT

    for path in paths:
        if max(y for op in path for y in op[2::2]) - level <= _SLIVER_HEIGHT:
            continue
        first, last = path[0], path[-1]
        is_open = abs(first[-2] - last[-2]) > 1e-9 or abs(first[-1] - last[-1]) > 1e-9
        if is_open and near(first):
            ends.append(first[-2])
            if first[-1] - level > _GROUND_TOLERANCE:
                path = [("M", first[-2], level), ("L", first[-2], first[-1]), *path[1:]]
        if is_open and near(last):
            ends.append(last[-2])
            if last[-1] - level > _GROUND_TOLERANCE:
                path = [*path, ("L", last[-2], level)]
        kept += path
    return kept, ends


def _shift_ops(ops: Ops, dx: float, dy: float) -> Ops:
    shifted: Ops = []
    for op in ops:
        coords = [v + (dx if i % 2 == 0 else dy) for i, v in enumerate(op[1:])]
        shifted.append((op[0], *coords))
    return shifted


def load_svg_piece(path: str | Path) -> SvgPiece:
    """The piece drawn in an svg file, see :func:`_parse_svg_piece`.

    Parsing is most of the time of a render, so the last few files are kept
    in memory until they change on disk. The piece returned is shared between
    renders (and threads): treat it as read-only.
    """
    stat = Path(path).stat()
    return _cached_piece(str(path), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=8)
def _cached_piece(path: str, _modified: int, _size: int) -> SvgPiece:
    return _parse_svg_piece(path)


def _parse_svg_piece(path: str | Path) -> SvgPiece:
    """Parse an svg file into millimeter-space shapes, keeping each path's own color.

    Technical lines are taken out of the artwork. When a file has any, the
    piece is cropped to its real artwork so a long scale line does not
    inflate its size. With a ground line, everything under it is cut off.
    """
    root = ET.parse(path).getroot()

    width = _mm(root.get("width", "0"))
    height = _mm(root.get("height", "0"))
    view_box = [float(v) for v in root.get("viewBox", f"0 0 {width} {height}").split()]
    vb_x, vb_y, vb_w, vb_h = view_box
    scale_x = width / vb_w if vb_w else 1.0
    scale_y = height / vb_h if vb_h else 1.0

    shapes: list[tuple[str, Ops]] = []
    technical: list[tuple[str, Ops]] = []
    ground: tuple[float, float, float] | None = None
    scale_line: tuple[float, float] | None = None

    def walk(elem: ET.Element, parent: Matrix) -> None:
        nonlocal ground, scale_line
        matrix = _multiply(parent, _parse_transform(elem.get("transform")))
        for child in elem:
            walk(child, matrix)
        d = _path_d(elem)
        color = element_color(elem)
        if not d or not color:
            return
        a, b, c, dd, e, f = matrix

        def to_mm(pt: complex) -> tuple[float, float]:
            x, y = pt.real, pt.imag
            mx = a * x + c * y + e
            my = b * x + dd * y + f
            # Source svg coordinates are y-down (like every svg), 0..height with
            # 0 at the top. Boxes.py's own drawing context is y-up -- every other
            # generator draws its content starting at y=0 (the cursor / "ground")
            # and extending up to +height, then SVGSurface flips that once to
            # y-down at output time. Mapping to (height - y) both undoes the extra
            # flip (upright again) and keeps the piece in the same [0, height]
            # band everything else uses, so it lands next to the cursor instead
            # of behind/under whatever was already drawn there (e.g. the
            # reference rectangle).
            return ((mx - vb_x) * scale_x, height - (my - vb_y) * scale_y)

        ops: Ops = []
        last_end = None
        for seg in parse_path(d):
            if last_end is None or abs(seg.start - last_end) > 1e-6:
                ops.append(("M", *to_mm(seg.start)))
            if isinstance(seg, Line):
                ops.append(("L", *to_mm(seg.end)))
            elif isinstance(seg, CubicBezier):
                ops.append(("C", *to_mm(seg.control1), *to_mm(seg.control2), *to_mm(seg.end)))
            elif isinstance(seg, QuadraticBezier):
                c1 = seg.start + 2 / 3 * (seg.control - seg.start)
                c2 = seg.end + 2 / 3 * (seg.control - seg.end)
                ops.append(("C", *to_mm(c1), *to_mm(c2), *to_mm(seg.end)))
            elif isinstance(seg, Arc):
                for i in range(1, _ARC_STEPS + 1):
                    ops.append(("L", *to_mm(seg.point(i / _ARC_STEPS))))
            last_end = seg.end
        if not ops:
            return

        key = color.lower()
        if key == Color.TECH_GROUND_HEX or key in Color.TECH_SCALE_LENGTHS:
            technical.append((key, ops))
            (x0, y0), (x1, y1) = ops[0][-2:], ops[-1][-2:]
            if key == Color.TECH_GROUND_HEX:
                ground = (min(x0, x1), max(x0, x1), (y0 + y1) / 2)
            else:
                scale_line = (math.hypot(x1 - x0, y1 - y0), Color.TECH_SCALE_LENGTHS[key])
            return
        shapes.append((color, ops))

    walk(root, _IDENTITY)

    if ground is not None:
        # Whatever the drawing has under the ground line (an old hand-drawn
        # tab) is cut off, and the tab spans the feet actually standing on it.
        level = ground[2]
        clipped: list[tuple[str, Ops]] = []
        ends: list[float] = []
        for color, ops in shapes:
            ops, _ = _clip_below(ops, level)
            ops, loose = _drop_slivers(ops, level)
            ends += loose
            if ops:
                clipped.append((color, ops))
        shapes = clipped
        if len(ends) >= 2:
            ground = (min(ends), max(ends), level)

    if technical:
        boxes = [box for _, ops in shapes if (box := ops_bbox(ops)) is not None]
        if boxes:
            min_x, min_y = min(b[0] for b in boxes), min(b[1] for b in boxes)
            if ground is not None:
                # The tab hangs from the ground line: keep it inside the piece
                # even when the line sits a hair below the drawn outline.
                min_y = min(min_y, ground[2])
            width = max(b[2] for b in boxes) - min_x
            height = max(b[3] for b in boxes) - min_y
            shapes = [(color, _shift_ops(ops, -min_x, -min_y)) for color, ops in shapes]
            technical = [(color, _shift_ops(ops, -min_x, -min_y)) for color, ops in technical]
            if ground is not None:
                ground = (ground[0] - min_x, ground[1] - min_x, ground[2] - min_y)

    return SvgPiece(width=width, height=height, shapes=shapes,
                    ground=ground, scale_line=scale_line, technical=technical)


def _replay(boxes, shapes: list[tuple[str, Ops]], override: list[float] | None = None,
            fill_outline: list[float] | None = None) -> None:
    """Stroke every shape in its own color (or *override*); *fill_outline* draws the
    solid-fill shapes a second time in that color."""
    ctx = boxes.ctx
    # Artwork is drawn in black; the solid-fill color may be overridden by the visitor.
    fill_rgbs = ([0.0, 0.0, 0.0], [float(v) for v in Color.SOLID_FILL])
    for color, ops in shapes:
        try:
            rgb = Color.from_hex(color) if color.startswith("#") else None
        except ValueError:
            rgb = None
        if rgb is None:
            continue
        passes = [override or rgb]
        if fill_outline is not None and override is None and [float(v) for v in rgb] in fill_rgbs:
            passes.append(fill_outline)
        for pass_rgb in passes:
            ctx.set_source_rgb(*pass_rgb)
            for op in ops:
                code = op[0]
                if code == "M":
                    ctx.move_to(op[1], op[2])
                elif code == "L":
                    ctx.line_to(op[1], op[2])
                elif code == "C":
                    ctx.curve_to(*op[1:])
            ctx.stroke()


def draw_piece(boxes, piece: SvgPiece, color: list[float] | None = None,
               technical: bool = False, fill_outline: list[float] | None = None) -> None:
    """Replay a parsed SvgPiece onto boxes.ctx at the current origin, mm for mm.

    *color* draws every shape in that one color (e.g. ``Color.ERROR``);
    *technical* also draws the technical lines, in their own colors;
    *fill_outline* draws the solid-fill shapes again in that color.
    """
    _replay(boxes, piece.shapes, color, fill_outline)
    if technical:
        _replay(boxes, piece.technical)
