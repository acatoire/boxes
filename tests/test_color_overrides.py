"""Regression tests for per-request color overrides (issue #35)."""
from __future__ import annotations

import pytest

from boxes.Color import Color

ROLES = list(Color.ROLE_LABELS)


def _snapshot() -> dict[str, list[float]]:
    return {role: list(getattr(Color, role)) for role in ROLES}


def test_apply_overrides_is_all_or_nothing() -> None:
    before = _snapshot()
    with pytest.raises(ValueError):
        Color.apply_overrides({"OUTER_CUT": "#00ff00", "INNER_CUT": "zz"})
    assert _snapshot() == before


def test_overridden_applies_then_restores() -> None:
    before = _snapshot()
    with Color.overridden({"OUTER_CUT": "#00ff00"}):
        assert Color.OUTER_CUT == [0.0, 1.0, 0.0]
    assert _snapshot() == before


def test_overridden_restores_on_invalid_value() -> None:
    before = _snapshot()
    with pytest.raises(ValueError):
        with Color.overridden({"OUTER_CUT": "#00ff00", "INNER_CUT": "zz"}):
            pass
    assert _snapshot() == before


def test_overridden_restores_when_block_raises() -> None:
    before = _snapshot()
    with pytest.raises(RuntimeError):
        with Color.overridden({"OUTER_CUT": "#00ff00"}):
            raise RuntimeError("render failed")
    assert _snapshot() == before


def test_server_invalid_color_does_not_leak() -> None:
    from boxes.scripts.boxesserver import BServer

    server = BServer()
    before = _snapshot()
    environ = {
        "PATH_INFO": "/ABox",
        "QUERY_STRING": "render=1&color_outer_cut=%2300ff00&color_inner_cut=zz",
        "wsgi.file_wrapper": lambda f, n: f,
        "wsgi.url_scheme": "http",
        "HTTP_HOST": "localhost",
    }
    statuses: list[str] = []
    server.serve(environ, lambda status, headers: statuses.append(status))
    assert statuses and not statuses[0].startswith("200")
    assert _snapshot() == before


def test_overridden_is_isolated_between_threads() -> None:
    import threading

    inside = threading.Event()
    release = threading.Event()
    seen_in_other_thread: list[list[float]] = []

    def render_with_override() -> None:
        with Color.overridden({"OUTER_CUT": "#00ff00"}):
            assert Color.OUTER_CUT == [0.0, 1.0, 0.0]
            inside.set()
            release.wait(5)

    def render_without_override() -> None:
        inside.wait(5)
        seen_in_other_thread.append(list(Color.OUTER_CUT))
        release.set()

    t1 = threading.Thread(target=render_with_override)
    t2 = threading.Thread(target=render_without_override)
    t1.start()
    t2.start()
    t1.join(5)
    t2.join(5)

    assert seen_in_other_thread == [list(Color.RED)]
    assert Color.OUTER_CUT == Color.RED


def test_class_assignment_still_changes_default() -> None:
    original = Color.OUTER_CUT
    try:
        Color.OUTER_CUT = Color.BLUE
        assert Color.OUTER_CUT == Color.BLUE
        with Color.overridden({"OUTER_CUT": "#00ff00"}):
            assert Color.OUTER_CUT == [0.0, 1.0, 0.0]
        assert Color.OUTER_CUT == Color.BLUE
    finally:
        Color.OUTER_CUT = original
