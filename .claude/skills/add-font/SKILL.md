---
name: add-font
description: Add or update a font in boxes/fonts so generators can engrave text as SVG paths (TTF/OTF required, woff2 conversion, licence, layout). Use when a font is added, a woff/woff2 font is provided, or engraved text comes out as a <text> element instead of paths.
---

# Add a font

## Why TTF/OTF is mandatory

`boxes/fontmanager.py` converts text to SVG paths with fontTools. fontTools reads `.woff2` only when the optional
`brotli` package is installed; without a `.ttf` or `.otf` the generator silently falls back to a `<text>` element,
which most laser-cutter software cannot engrave. When both exist, the path engine prefers `.ttf`; keep the `.woff2`
for browser `@font-face` (`static/fonts.css`).

## Layout

```
boxes/fonts/<family>/
    <font>.ttf        # required for text-to-path
    <font>.woff2      # optional, browser embedding
    OFL.txt           # licence, required
```

Only add fonts whose licence allows redistribution (OFL, Apache, …) and commit the licence file.

## Convert woff/woff2 to ttf

One file:

```bash
python -c "from fontTools.ttLib import TTFont; f = TTFont('boxes/fonts/myfont/my-font.woff2'); f.flavor = None; f.save('boxes/fonts/myfont/my-font.ttf')"
```

Every woff/woff2 without a ttf:

```bash
python - <<'EOF'
from pathlib import Path
from fontTools.ttLib import TTFont

for src in Path("boxes/fonts").rglob("*.woff*"):
    ttf = src.with_suffix(".ttf")
    if not ttf.exists():
        font = TTFont(str(src))
        font.flavor = None
        font.save(str(ttf))
        print(f"Converted: {ttf}")
EOF
```

(woff2 decoding needs `pip install brotli` for the conversion itself.)

## Check

Render a generator that uses the font with text-to-path enabled and confirm the SVG contains `<path>` elements, not
`<text>`. If a reference SVG changes, follow the `update-reference-svg` skill.
