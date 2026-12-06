"""Static and font file serving must never leave their folder (issue #37)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from boxes.scripts.boxesserver import BServer


@pytest.fixture()
def static_root(tmp_path: Path) -> Path:
    """A static folder with a samples/ subfolder and a secret file next to it."""
    root = tmp_path / "static"
    (root / "samples").mkdir(parents=True)
    (root / "a.b").mkdir()  # directory whose name passes the old filename regex
    (root / "style.css").write_text("body {}")
    (root / "samples" / "Foo.jpg").write_bytes(b"jpg")
    (tmp_path / "secret.txt").write_text("SECRET")
    return root


def _get(server: BServer, path: str) -> tuple[str, bytes]:
    statuses: list[str] = []
    environ: dict[str, Any] = {
        "PATH_INFO": path,
        "QUERY_STRING": "",
        "wsgi.file_wrapper": lambda f, n: [f.read()],
        "wsgi.url_scheme": "http",
        "HTTP_HOST": "localhost",
    }
    body = b"".join(server.serve(environ, lambda status, headers: statuses.append(status)))
    return statuses[0], body


@pytest.fixture()
def server(static_root: Path) -> BServer:
    return BServer(static_path=str(static_root))


def test_serves_regular_static_file(server: BServer) -> None:
    assert _get(server, "/static/style.css") == ("200 OK", b"body {}")


def test_serves_sample_from_static(server: BServer) -> None:
    assert _get(server, "/static/samples/Foo.jpg") == ("200 OK", b"jpg")


@pytest.mark.parametrize(
    "path",
    [
        "/static/samples/../../secret.txt",
        "/static/samples/../../../secret.txt",
        "/static/a.b/../../secret.txt",
        "/static/samples/%2e%2e/%2e%2e/secret.txt",
        "/boxes/fonts/x/../../../secret.txt",
    ],
)
def test_parent_directory_is_refused(server: BServer, path: str) -> None:
    status, body = _get(server, path)
    assert status.startswith("404")
    assert b"SECRET" not in body


def test_missing_thumbnail_falls_back_to_placeholder(server: BServer, static_root: Path) -> None:
    (static_root / "needs-image.png").write_bytes(b"png")
    assert _get(server, "/static/samples/Nope-thumb.jpg") == ("200 OK", b"png")


def test_thumbnail_traversal_does_not_fall_back_outside(server: BServer) -> None:
    status, body = _get(server, "/static/samples/../../secret-thumb.jpg")
    assert b"SECRET" not in body


def test_serves_extra_photo_next_to_generator(server: BServer) -> None:
    """Extra photos referenced from a description (ClassName-2.jpg) come from the generator folder."""
    folder = Path(__file__).parent.parent / "boxes/generators/flex/roundedtrapezoidbox"
    expected = (folder / "roundedtrapezoidbox-2.jpg").read_bytes()
    assert _get(server, "/static/samples/RoundedTrapezoidBox-2.jpg") == ("200 OK", expected)
