---
name: new-generator
description: Create a new Boxes.py generator (laser-cut part or box) in this repo – folder layout, class skeleton, ui_group and tags, parameters, drawing API, reference SVG, photos and thumbnail. Use when asked to add, port or scaffold a generator.
---

# New generator

## 1. Folder and files

Each generator has its own folder in the matching category (`boxes`, `display`, `electronic`, `flex`, `game`,
`hole`, `miniature`, `misc`, `part`, `project`, `shelves`, `tool`, `toy`, `tray`):

```
boxes/generators/<category>/<snake_name>/
    __init__.py              # the generator class
    <snake_name>.svg         # reference SVG, generated (step 5)
    <snake_name>.jpg         # photo, ~1200 px wide (optional)
    <snake_name>-thumb.jpg   # 200 px wide thumbnail (optional)
```

Class name in `CamelCase`. Modules or folders starting with `_` are not discovered.

## 2. Skeleton

Start from `boxes/generators/_template.py` (it carries the GPL header and every `addSettingsArgs` option), then:

```python
from __future__ import annotations

from boxes import *


class MyWidget(Boxes):
    """One-line description shown in the web UI."""

    ui_group = "Misc"
    tags: list[str] = ["new"]

    description = """
Longer Markdown description: assembly steps, tips.
"""

    my_param: float = 10.0  # typed stub, value set by argparse

    def __init__(self) -> None:
        Boxes.__init__(self)
        self.addSettingsArgs(edges.FingerJointSettings)
        self.buildArgParser(x=100, y=100, h=100)
        self.argparser.add_argument(
            "--my_param", action="store", type=float, default=10.0,
            help="what it does [mm]")

    def render(self) -> None:
        ...
```

- `ui_group` must be a name from `ui_groups` in `boxes/generators/__init__.py`: `Box`, `Flex`, `Tray`, `Shelf`,
  `WallMounted`, `Holes`, `Part`, `Electronic`, `Project`, `Toy`, `Tool`, `Game`, `Display`, `Misc`. An unknown
  name (such as the template's `"Unstable"`) silently falls back to `Misc`.
- Flag status with `tags` instead: `"new"`, `"wip"`, `"unstable"` get a badge in the web UI; other strings show as
  plain tags.
- `buildArgParser(...)` adds the standard dimensions (`x`, `y`, `h`, `hi`, `sx`, `sy`, `outside`, …). See
  `documentation/src/generator_stepper_migration.md` for the `stepper=True` option.
- Metric defaults only, and every dimension comes from a parameter.

## 3. Drawing API (on `self`)

| Need                  | Call                                                                          |
|-----------------------|-------------------------------------------------------------------------------|
| Straight / turn       | `edge(length)`, `corner(degrees, radius=0)`, `polyline(10, 90, 10, 90, …)`    |
| Position              | `moveTo(x, y, degrees=0)`, `with self.saved_context(): …`                     |
| Box walls             | `rectangularWall(x, y, edges="ffff", move="right")`, `polygonWall(borders)`   |
| Plates                | `roundedPlate(x, y, r, edge="e", …)`                                          |
| Holes (`INNER_CUT`)   | `hole(x, y, r=0, d=0)`, `rectangularHole(x, y, dx, dy, r=0)`, `dHole(x, y, d=…)` |
| Parts                 | `self.parts.disc(d, …)`, `self.parts.wavyKnob(d, …)`, `self.parts.ringSegment(…)` |
| Many copies           | `partsMatrix(n, width, move, part, *args)`                                    |
| Text                  | `text("A", x, y, angle=0, align="middle center", fontsize=10, color=Color.ETCHING)` |
| Color                 | `set_source_color(Color.ETCHING)`                                             |
| Dates                 | `self.dateStamp()` – never `date.today()`                                     |
| Gears                 | `self.gears(teeth=20, dimension=2.0, …)`                                      |

`move=` controls placement: `"right"`, `"up"`, `"right only"` / `"up only"` (move without drawing), `""` (in place).
Use the color roles from CLAUDE.md, `self.burn` for exact geometry, `@restore` / `@holeCol` decorators where they fit.
Narrow the context once: `ctx = cast(Context, self.ctx)`.

## 4. Check types

```bash
python -m mypy boxes/generators/<category>/<snake_name>/__init__.py
```

## 5. Reference SVG and tests

```bash
python scripts/regen_svg.py MyWidget
python -m pytest -q
```

To test non-default arguments, add an entry to `examples.yml` (`box_type` + `args`) and run
`python scripts/regen_svg.py --examples`; it writes `<snake_name>_<hash8>.svg` next to the generator. Follow the
`update-reference-svg` skill to review the result. The generator must print nothing.

## 5b. Translations

The CI requires French to be complete: regenerate `po/boxes.py.pot`, then translate the docstring, `description`,
parameter names and help texts of the new generator in `po/fr.po` (`update-translations` skill). Otherwise
`tests/test_translations.py` fails.

## 6. Photo and thumbnail (optional)

Compress the photo (e.g. TinyPNG), save it as `<snake_name>.jpg`, then create the thumbnail next to it:

```bash
magick <snake_name>.jpg -thumbnail 200x10000 <snake_name>-thumb.jpg
```

(`scripts/gen_thumbnails.sh` still targets the old `static/samples/` folder.) Without a thumbnail the web UI shows
`static/needs-image.png`.
