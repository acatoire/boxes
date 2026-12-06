from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from boxes.i18n import N_

# Per-context role overrides ({ROLE_NAME: [r, g, b]}). Each thread (and each
# asyncio task) has its own context, so overrides applied while rendering one
# request are never seen by a render running concurrently in another thread.
_role_overrides: ContextVar[dict[str, list[float]] | None] = ContextVar(
    "boxes_color_role_overrides", default=None
)


class _Role:
    """Class-level descriptor for a color role (lives on the metaclass).

    Reading ``Color.OUTER_CUT`` returns the override active in the current
    context, else the default. Assigning ``Color.OUTER_CUT = ...`` changes the
    default for every context, as a plain class attribute did before.
    """

    def __set_name__(self, owner: type, name: str) -> None:
        self.role = name

    # ``cls`` is typed ``Any``: mypy passes ``None`` for class-level access
    # through a metaclass descriptor, while at runtime it is the Color class.
    def __get__(self, cls: Any, owner: type | None = None) -> list[float]:
        if cls is None:
            raise AttributeError(self.role)
        overrides = _role_overrides.get()
        if overrides is not None and self.role in overrides:
            return overrides[self.role]
        return cls._role_defaults[self.role]

    def __set__(self, cls: Any, value: list[float]) -> None:
        cls._role_defaults[self.role] = value


class _ColorMeta(type):
    _role_defaults: dict[str, list[float]]

    OUTER_CUT = _Role()
    INNER_CUT = _Role()
    ETCHING = _Role()
    ETCHING_DEEP = _Role()
    SOLID_FILL = _Role()
    ANNOTATIONS = _Role()


class Color(metaclass=_ColorMeta):
    BLACK   = [ 0.0, 0.0, 0.0 ]
    BLUE    = [ 0.0, 0.0, 1.0 ]
    GREEN   = [ 0.0, 1.0, 0.0 ]
    RED     = [ 1.0, 0.0, 0.0 ]
    CYAN    = [ 0.0, 1.0, 1.0 ]
    YELLOW  = [ 1.0, 1.0, 0.0 ]
    MAGENTA = [ 1.0, 0.0, 1.0 ]
    WHITE   = [ 1.0, 1.0, 1.0 ]

    # Role colors (OUTER_CUT, INNER_CUT, ...) are properties defined on the
    # metaclass; these are their defaults.
    _role_defaults: dict[str, list[float]] = {
        "OUTER_CUT": RED,
        "INNER_CUT": MAGENTA,
        "ETCHING": BLUE,
        "ETCHING_DEEP": CYAN,
        "SOLID_FILL": BLACK,
        "ANNOTATIONS": GREEN,
    }

    # Technical lines: marks an artist draws in a source svg to give the
    # generator information (where the ground is, how long 1 m is). They are
    # recognised by their exact color, never cut or engraved, and hidden
    # from the output unless the generator is asked to show them. The oranges
    # look alike on purpose; each value has exactly one meaning.
    TECH_GROUND     = [ 1.0, 128 / 255, 0.0 ]  # #ff8000
    TECH_SCALE_10CM = [ 1.0, 138 / 255, 0.0 ]  # #ff8a00
    TECH_SCALE_50CM = [ 1.0, 148 / 255, 0.0 ]  # #ff9400
    TECH_SCALE_1M   = [ 1.0, 158 / 255, 0.0 ]  # #ff9e00
    TECH_SCALE_2M   = [ 1.0, 168 / 255, 0.0 ]  # #ffa800

    # Real-world length [m] each scale line stands for.
    TECH_SCALE_LENGTHS: dict[str, float] = {
        "#ff8a00": 0.1,
        "#ff9400": 0.5,
        "#ff9e00": 1.0,
        "#ffa800": 2.0,
    }
    TECH_GROUND_HEX = "#ff8000"

    # A piece that cannot be built as configured (e.g. a base too small for
    # its miniature) is drawn in this color instead of its own.
    ERROR = [ 128 / 255, 0.0, 1.0 ]  # #8000ff

    # Human-readable labels and descriptions for the settings UI.
    ROLE_LABELS: dict[str, tuple[str, str]] = {
        "OUTER_CUT":   (N_("Outer Cut"),   N_("Perimeter cuts – the material contour that falls out.")),
        "INNER_CUT":   (N_("Inner Cut"),   N_("Interior cuts – holes, pockets and slots.")),
        "ANNOTATIONS": (N_("Annotations"), N_("Assembly guides and debug marks – never sent to the laser.")),
        "ETCHING":     (N_("Etching"),     N_("Surface engravings, score numbers and decorative marks.")),
        "ETCHING_DEEP":(N_("Deep Etching"),N_("Deep engravings that go further into the material surface.")),
        "SOLID_FILL":  (N_("Solid Fill"),  N_("Solid-filled areas used by some generators.")),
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
        return f"#{round(color[0] * 255):02x}{round(color[1] * 255):02x}{round(color[2] * 255):02x}"

    @classmethod
    def _parse_overrides(cls, overrides: dict[str, str]) -> dict[str, list[float]]:
        """Parse every known role; raise ``ValueError`` on any invalid value."""
        return {
            role: cls.from_hex(hex_val)
            for role, hex_val in overrides.items()
            if role in cls.ROLE_LABELS
        }

    @classmethod
    def apply_overrides(cls, overrides: dict[str, str]) -> None:
        """Change the default role colors globally, for every thread.

        All values are parsed before any default is changed, so an invalid
        value raises ``ValueError`` without leaving a partial override behind.
        Use :meth:`overridden` for a temporary, per-request override.
        """
        for role, rgb in cls._parse_overrides(overrides).items():
            cls._role_defaults[role] = rgb

    @classmethod
    @contextmanager
    def overridden(cls, overrides: dict[str, str]) -> Iterator[None]:
        """Apply *overrides* for the duration of the ``with`` block.

        The overrides are visible only in the current thread / context, so
        concurrent renders do not see each other's colors. They are removed on
        exit, including when the block raises. An invalid value raises
        ``ValueError`` before anything is applied.
        """
        parsed = cls._parse_overrides(overrides)
        current = _role_overrides.get() or {}
        token = _role_overrides.set({**current, **parsed})
        try:
            yield
        finally:
            _role_overrides.reset(token)
