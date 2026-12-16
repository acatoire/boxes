"""Outline of the wide solid-fill areas (boxes.fill_outline, FillOutlineSettings)."""
from __future__ import annotations

import re

from boxes import Boxes, Color
from boxes.fill_outline import outline_solid_fill, solid_fill_area, wide_outline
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
    assert render("--FillOutline_min_width=0").count(BLUE) > render().count(BLUE)  # thin line too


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
