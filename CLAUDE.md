# CLAUDE.md – boxes (acatoire fork)

Fork of [florianfesti/boxes](https://github.com/florianfesti/boxes): a Python (≥ 3.12) library and web app that
generates parametric SVG cutting plans for laser cutters. Each *generator* is a `boxes.Boxes` subclass whose
`render()` draws cut paths, engravings and annotations.

This fork adds a touch-friendly web UI (hub, categories, colors, machine, shops, themes), a folder per generator with
its reference SVG and photos, and many new generators (games, miniatures, labels…).

## Repository map

| Path                                        | What lives there                                                            |
|---------------------------------------------|-----------------------------------------------------------------------------|
| `boxes/__init__.py`                         | `Boxes` base class: drawing API, arg parsing, `open()/render()/close()`     |
| `boxes/edges.py`, `boxes/parts.py`          | Edge types (finger joints, hinges…) and reusable parts (discs, knobs…)      |
| `boxes/Color.py`                            | Laser color roles; per-request overrides via `Color.overridden()`           |
| `boxes/generators/<category>/<name>/`       | One generator: `__init__.py`, `<name>.svg` (reference), `<name>.jpg`, thumb |
| `boxes/generators/__init__.py`              | Auto-discovery and the list of `ui_groups`                                  |
| `boxes/generators/_template.py`             | Starting point for a new generator                                          |
| `boxes/scripts/boxesserver.py`              | WSGI app (`BServer`): routing, static files, rendering                      |
| `boxes/scripts/pages/*.py`                  | One mixin per web page; shared code in `base.py` and `header.py`            |
| `boxes/scripts/pages/templates/`            | Jinja2 templates of the web pages (`base.html` layout)                      |
| `static/`                                   | CSS/JS per page, `theme/*.json`, `shops/*.json`                             |
| `tests/test_svg.py`                         | Renders every generator and compares byte-for-byte with its reference SVG   |
| `examples.yml`                              | Extra test cases with non-default args, skipped/broken generators           |
| `scripts/regen_svg.py`                      | Regenerates reference SVGs                                                  |
| `documentation/src/`                        | Sphinx docs                                                                 |

## Commands

```bash
python -m pytest -q                         # full suite (fast, ~10 s)
python -m mypy boxes/                       # type check (config in pyproject.toml)
python scripts/regen_svg.py MyGenerator     # regenerate one reference SVG (--all, --examples)
python scripts/gen_artist_galleries.py      # pre-render the artist patchworks (build step of the Dockerfile)
pre-commit run --all-files                  # everything CI runs (precommit.yml, Python 3.12)
python -m boxes.scripts.boxesserver         # local web server on http://localhost:8000
docker-compose up                           # gunicorn with reload on http://localhost:4455
boxes MyGenerator --thickness=3 --output=out.svg   # CLI
```

## Rules that always apply

**Typing** – every new `.py` file starts with `from __future__ import annotations`; every function has parameter and
return annotations; use `list[str]`, `X | None` (never `List`, `Optional`, `Union`). Generator parameters set by
argparse get a typed class-level stub (`my_param: float = 10.0`). Narrow `self.ctx` once with
`ctx = cast(Context, self.ctx)` and use `ctx` afterwards. Suppress pre-existing errors only with a narrow
`# type: ignore[<code>]` on the exact line. Run mypy on touched files before the tests.

**Reproducible output** – reference SVGs are compared byte-for-byte, so a render must not depend on the date, the
clock or unseeded randomness. Use `self.dateStamp()` for dates (fixed placeholder in reproducible mode) and
`random` (the tests seed it). Any change that alters a generator's output requires regenerating its reference SVG and
reviewing the SVG diff.

**No global state during a render** – the server may render several requests in parallel threads. Never mutate class
attributes or module globals while rendering; use `Color.overridden({...})` for per-request colors.

**Colors** – never deviate from the roles in `boxes/Color.py`:

| Role                 | Default         | Use                                  |
|----------------------|-----------------|--------------------------------------|
| `Color.OUTER_CUT`    | red `#ff0000`   | Perimeter cuts, the part falls out   |
| `Color.INNER_CUT`    | magenta         | Holes, pockets, slots                |
| `Color.ETCHING`      | blue            | Engraved text, numbers, marks        |
| `Color.ETCHING_DEEP` | cyan            | Deep engravings                      |
| `Color.SOLID_FILL`   | black           | Filled areas                         |
| `Color.ANNOTATIONS`  | green           | Assembly guides, never sent to laser |

**Generators** – no `print()` or logging (tests assert empty stdout/stderr); no hard-coded dimensions, use
parameters with metric defaults; use `self.thickness` and `self.burn` (e.g. `r - self.burn` for exact holes);
`@restore` keeps the coordinate system, `@holeCol` switches to `INNER_CUT`.

**Web UI** – HTML lives in Jinja2 templates (`boxes/scripts/pages/templates/`, autoescaped); the page mixin in
`boxes/scripts/pages/` only prepares data and calls `self.render_template(...)`. No multi-line HTML in Python
f-strings: only tiny fragments, escaped with `html.escape()`. Styling in the page's own CSS file in `static/`,
behaviour in its JS file, no inline `<style>`. Details in the `web-ui-page` skill.

**Files** – every new `.py` file carries the GPL-3.0-or-later header (copy it from `_template.py`). No `eval()`.
New dependencies must be added to `pyproject.toml` (`dependencies`, or `[dependency-groups]` for dev tools), `documentation/src/install.rst`,
`documentation/src/install/*` and `scripts/Dockerfile`; avoid them unless necessary.

## Git workflow

- This is a fork: open PRs against **`acatoire/boxes` `master`**, never against `florianfesti/boxes` unless the task
  is an explicit upstream backport.
- One feature or fix per branch; PRs are squash-merged.
- PR description states the problem, the fix and how it was tested; reference the issue (`Closes #N`).

## Skills and agents

Task-specific instructions live in `.claude/skills/` and are loaded when relevant:

- `new-generator` – create a generator (folder, skeleton, parameters, reference SVG, photos)
- `update-reference-svg` – regenerate and review reference SVGs after an output change
- `web-ui-page` – add or change a page of the touch web UI (mixin, CSS, JS, HTML templates, themes, shops)
- `add-font` – add a font usable for text-to-path engraving
- `update-translations` – refresh `.pot`, `.po` and `.mo` files

Agents in `.claude/agents/`:

- `generator-reviewer` – reviews a generator against the conventions above
- `upstream-backport` – prepares changes for a PR to `florianfesti/boxes`

## Communication

Keep it short and simple: no walls of bullets, no recap of what was just done, say what matters next.
