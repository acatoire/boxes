"""Outline of the wide solid-fill areas (boxes.fill_outline, FillOutlineSettings)."""
from __future__ import annotations

import re

from boxes import Boxes, Color
from boxes.fill_outline import outline_solid_fill, silhouette_edge, solid_fill_area, wide_outline
from boxes.settings.fill_outline_settings import FillOutlineSettings

BLUE = 'stroke="rgb(0,0,255)"'


class Sample(Boxes):
    """A wide black square, a thin black line and a text, in black."""

    def __init__(self) -> None:
        Boxes.__init__(self)
        self.addSettingsArgs(FillOutlineSettings, enabled=True)

    def render(self) -> None:
        self.set_source_color(Color.SOLID_FILL)
        self.moveTo(6, 6)
        self.polyline(8, 90, 8, 90, 8, 90, 8)            # wide: 8 mm
        self.ctx.stroke()
        self.set_source_color(Color.SOLID_FILL)
        self.moveTo(30, 5)
        self.polyline(10, 90, 0.15, 90, 10, 90, 0.15)   # thin: 0.15 mm
        self.ctx.stroke()


def render(*args: str) -> str:
    box = Sample()
    box.parseArgs(["--reference=0", *args])
    box.open()
    box.render()
    return box.close().getvalue().decode()


def test_only_the_wide_black_areas_get_the_border() -> None:
    box = Sample()
    box.parseArgs(["--reference=0"])
    box.open()
    box.render()
    box.ctx.stroke()
    area = solid_fill_area(box.surface, Color.SOLID_FILL)
    assert area is not None
    lines = wide_outline(area, 0.4)
    xs = [x for line in lines for x, _ in line]
    assert lines and max(xs) < 25            # around the square only, not the thin line at x=30


def test_border_follows_the_setting() -> None:
    assert BLUE in render()
    assert BLUE not in render("--FillOutline_enabled=0")
    no_thin = "--FillOutline_thin_lines=0"
    assert render("--FillOutline_min_width=0", no_thin).count(BLUE) > render(no_thin).count(BLUE)  # thin line too


def test_outline_of_a_text_hugs_its_letters() -> None:
    class Text(Boxes):
        def render(self) -> None:
            self.ctx.set_font("unifrakturCook")
            self.text("Hello", 0, 0, fontsize=8, color=Color.SOLID_FILL)

    box = Text()
    box.parseArgs(["--reference=0"])
    box.open()
    box.render()
    box.ctx.stroke()
    assert outline_solid_fill(box.surface, Color.SOLID_FILL, Color.ETCHING, 0.4) > 0
    xs = [c[1] for part in box.surface.parts for path in part.pathes
          if path.params["rgb"] == tuple(Color.ETCHING) for c in path.path]
    assert 0 <= min(xs) < 2 and 15 < max(xs) < 30   # where the 8 mm "Hello" is written


def test_outer_edge_of_a_thin_outline_keeps_only_its_outside() -> None:
    from shapely.geometry import Polygon, box

    ring = box(0, 0, 10, 10).difference(box(0.15, 0.15, 9.85, 9.85))   # outline 0.15 mm wide
    stroke = box(20, 0, 20.15, 10)                                      # a lone thin stroke
    area = ring.union(stroke)
    assert wide_outline(area, 0.4) == []
    lines = wide_outline(area, 0.4, silhouette_edge(area, 0.4))
    points = [p for line in lines for p in line]
    assert points and all(x < 15 for x, _ in points)                    # not the lone stroke
    inside = Polygon([(0.1, 0.1), (9.9, 0.1), (9.9, 9.9), (0.1, 9.9)])
    assert not any(inside.contains(Polygon([(x, y), (x + 1e-3, y), (x, y + 1e-3)])) for x, y in points)
    assert sum(1 for x, y in points if x in (0, 10) or y in (0, 10)) == len(points)


def test_force_outer_edge_is_on_by_default_for_drawing_and_text() -> None:
    box = Sample()
    box.parseArgs([])
    assert box.FillOutline_force_outer_edge_drawing is True  # type: ignore[attr-defined]
    assert box.FillOutline_force_outer_edge_text is True  # type: ignore[attr-defined]
    box.parseArgs(["--FillOutline_force_outer_edge_text=0"])
    assert box.FillOutline_force_outer_edge_text is False  # type: ignore[attr-defined]


def test_no_outline_along_a_cut_line() -> None:
    from shapely.geometry import LineString, box

    square = box(0, 0, 8, 8)
    assert wide_outline(square, 0.4)
    cut = LineString([(-1, 0), (9, 0)])                   # the cut runs along the bottom edge
    lines = wide_outline(square, 0.4, avoid=cut)
    assert lines and all(y > 0.1 for line in lines for _, y in line)


def _blue_and_black(thin_lines: bool) -> tuple[list[tuple[float, float]], int]:
    """Blue points and number of black commands of Sample, before it is written."""
    box = Sample()
    box.parseArgs(["--reference=0"])
    box.open()
    box.render()
    box.ctx.stroke()
    outline_solid_fill(box.surface, Color.SOLID_FILL, Color.ETCHING, 0.4, thin_lines=thin_lines)
    blue = [(c[1], c[2]) for part in box.surface.parts for path in part.pathes
            if path.params["rgb"] == tuple(Color.ETCHING) for c in path.path]
    black = sum(len(path.path) for part in box.surface.parts for path in part.pathes
                if path.params["rgb"] == tuple(Color.SOLID_FILL))
    return blue, black


def test_thin_black_line_becomes_one_centerline() -> None:
    from shapely.geometry import box

    from boxes.fill_outline import thin_centerline

    # A 0.15 mm wide stroke, 10 mm long: its centerline runs along x = 0.075.
    lines = thin_centerline(box(0, 0, 0.15, 10), 0.4)
    assert lines.length > 9
    points = [p for g in getattr(lines, "geoms", [lines]) for p in g.coords]
    assert all(abs(x - 0.075) < 0.02 for x, _ in points)
    # A wide square has none (its corners are pruned).
    assert thin_centerline(box(0, 0, 8, 8), 0.4).is_empty


def test_thin_lines_option_replaces_the_thin_black_by_a_line() -> None:
    blue, black = _blue_and_black(thin_lines=True)
    blue_off, black_off = _blue_and_black(thin_lines=False)
    # One more line, inside Sample's thin stroke (x from 11 to 11.15 once
    # the turtle has turned, 10 mm long) ...
    extra = [p for p in blue if p not in blue_off]
    assert extra and all(11 < x < 11.15 for x, _ in extra)
    assert max(y for _, y in extra) - min(y for _, y in extra) > 9
    # ... and the stroke is no longer filled.
    assert black < black_off
