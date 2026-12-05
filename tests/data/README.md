# tests/data

Output folder of `tests/test_svg.py`, **not** reference files: the reference SVG of
each generator lives next to its source (`boxes/generators/<category>/<name>/<name>.svg`).

The tests write every rendered SVG here only when asked:

```bash
BOXES_TEST_OUTPUT=tests/data python -m pytest tests/test_svg.py
```

CI does this and uploads the files as the `generated-testdata-py<version>` artifact.
The `*.svg` files are ignored by git.
