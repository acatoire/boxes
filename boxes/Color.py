from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager


class Color:
    BLACK  = [ 0.0, 0.0, 0.0 ]
    BLUE    = [ 0.0, 0.0, 1.0 ]
    GREEN   = [ 0.0, 1.0, 0.0 ]
    RED     = [ 1.0, 0.0, 0.0 ]
    CYAN    = [ 0.0, 1.0, 1.0 ]
    YELLOW  = [ 1.0, 1.0, 0.0 ]
    MAGENTA = [ 1.0, 0.0, 1.0 ]
    WHITE   = [ 1.0, 1.0, 1.0 ]

    OUTER_CUT = RED
    INNER_CUT = MAGENTA
    ETCHING = BLUE
    ETCHING_DEEP = CYAN
    SOLID_FILL = BLACK
    ANNOTATIONS = GREEN

    # Human-readable labels and descriptions for the settings UI.
    ROLE_LABELS: dict[str, tuple[str, str]] = {
        "OUTER_CUT":   ("Outer Cut",   "Perimeter cuts – the material contour that falls out."),
        "INNER_CUT":   ("Inner Cut",   "Interior cuts – holes, pockets and slots."),
        "ANNOTATIONS": ("Annotations", "Assembly guides and debug marks – never sent to the laser."),
        "ETCHING":     ("Etching",     "Surface engravings, score numbers and decorative marks."),
        "ETCHING_DEEP":("Deep Etching","Deep engravings that go further into the material surface."),
        "SOLID_FILL":  ("Solid Fill",  "Solid-filled areas used by some generators."),
    }

    @staticmethod
    def from_hex(hex_color: str) -> list[float]:
        """Convert a CSS hex color (#rrggbb) to a [r, g, b] list of floats 0–1."""
        h = hex_color.lstrip("#")
        if len(h) != 6:
            raise ValueError(f"Invalid hex color: {hex_color!r}")
        return [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]

    @staticmethod
    def to_hex(color: list[float]) -> str:
        """Convert a [r, g, b] float list to a CSS hex string (#rrggbb)."""
        return "#{:02x}{:02x}{:02x}".format(
            round(color[0] * 255),
            round(color[1] * 255),
            round(color[2] * 255),
        )

    @classmethod
    def apply_overrides(cls, overrides: dict[str, str]) -> None:
        """Apply a dict of {ROLE_NAME: '#rrggbb'} overrides to the class attributes.

        All values are parsed before any attribute is changed, so an invalid
        value raises ``ValueError`` without leaving a partial override behind.
        """
        parsed = {
            role: cls.from_hex(hex_val)
            for role, hex_val in overrides.items()
            if role in cls.ROLE_LABELS
        }
        for role, rgb in parsed.items():
            setattr(cls, role, rgb)

    @classmethod
    @contextmanager
    def overridden(cls, overrides: dict[str, str]) -> Iterator[None]:
        """Apply *overrides* for the duration of the ``with`` block.

        The role colors are always restored on exit, including when an
        override value is invalid or the block raises.
        """
        saved = {role: getattr(cls, role) for role in cls.ROLE_LABELS}
        try:
            cls.apply_overrides(overrides)
            yield
        finally:
            for role, value in saved.items():
                setattr(cls, role, value)
