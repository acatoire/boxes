---
name: update-reference-svg
description: Regenerate and review the reference SVGs that tests/test_svg.py compares byte-for-byte, after any change to a generator, edges, parts or boxes/drawing.py. Use when a test_default_generator or test_additonal_generator test fails with "SVG files are not equal", or before committing an output change.
---

# Update reference SVGs

`tests/test_svg.py` renders every generator with `metadata["reproducible"] = True` and a seeded `random`, then
compares the bytes with the reference stored next to the generator (`<category>/<name>/<name>.svg`, plus
`<name>_<hash8>.svg` for each `examples.yml` entry). To keep the rendered output for inspection, run with
`BOXES_TEST_OUTPUT=tests/data` (git-ignored; CI does this and uploads them as an artifact).

## Steps

1. **Find what changed.** Run `python -m pytest -q` and list the failing generators.
2. **Decide whether the change is intended.** A failure in a generator you did not touch usually means a shared
   change (edges, parts, drawing, Color) – check it is wanted before regenerating anything.
3. **Check reproducibility.** If the diff is a date, a time or random values, fix the generator instead
   (`self.dateStamp()`, use `random`, no `datetime.now()`), never commit a reference that changes daily.
4. **Regenerate only what is needed:**

   ```bash
   python scripts/regen_svg.py MyGenerator OtherGenerator
   python scripts/regen_svg.py --examples      # hash-suffixed files from examples.yml
   python scripts/regen_svg.py --all           # only after a deliberate global change
   ```

5. **Review the SVG diff** with `git diff --stat -- '*.svg'` and `git diff -- path/to/name.svg`. The change must
   match the intent (e.g. only one `<text>` line, or only coordinates of the modified part). Large unexpected
   rewrites mean something else changed.
6. **Re-run** `python -m pytest -q` until it passes, then commit code and SVGs together.

Generators listed under `skipGenerators` / `brokenGenerators` in the `__ALL__` entry of `examples.yml` are not
compared.
