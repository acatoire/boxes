"""Smoke tests: every web UI page renders through the WSGI app."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

import pytest

from boxes.generators.miniature.library import discover_artists
from boxes.scripts.boxesserver import BServer


@pytest.fixture(scope="module")
def server() -> BServer:
    return BServer()


def _get(server: BServer, path: str, query: str = "") -> tuple[str, dict[str, str], bytes]:
    captured: dict[str, Any] = {}
    environ: dict[str, Any] = {
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "wsgi.file_wrapper": lambda f, n: [f.read()],
        "wsgi.url_scheme": "http",
        "HTTP_HOST": "localhost",
        "HTTP_ACCEPT_LANGUAGE": "en",
    }

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = status
        captured["headers"] = dict(headers)

    result = server.serve(environ, start_response)
    body = b"".join(part if isinstance(part, bytes) else part.encode() for part in result)
    return captured["status"], captured["headers"], body


@pytest.mark.parametrize(
    "path, query",
    [
        ("/", ""),
        ("/TouchHub", ""),
        ("/TouchHub", "language=fr"),
        ("/colors", ""),
        ("/machine", ""),
        ("/categories", ""),
        ("/hideconfig", ""),
        ("/memo", ""),
        ("/miniaturelines", ""),
        ("/ABox", ""),
    ],
)
def test_html_page_renders(server: BServer, path: str, query: str) -> None:
    status, headers, body = _get(server, path, query)
    assert status == "200 OK"
    assert headers["Content-type"].startswith("text/html")
    assert body.startswith(b"<!DOCTYPE html>")
    # The legacy Menu / Gallery pages are gone: no link may point to them.
    assert b'href="Menu' not in body
    assert b'href="Gallery' not in body


def test_generator_renders_svg(server: BServer) -> None:
    status, headers, body = _get(server, "/ABox", "render=1")
    assert status == "200 OK"
    assert b"<svg" in body


def test_invalid_argument_shows_error_page(server: BServer) -> None:
    status, _, body = _get(server, "/ABox", "render=1&x=abc")
    assert status == "200 OK"
    assert b"An error occurred!" in body


@pytest.mark.parametrize("path", ["/Menu", "/Gallery", "/NoSuchGenerator"])
def test_unknown_page_redirects_to_hub(server: BServer, path: str) -> None:
    status, headers, _ = _get(server, path, "language=fr")
    assert status == "302 Found"
    assert headers["Location"] == "/TouchHub?language=fr"


def test_shop_redirect(server: BServer) -> None:
    status, headers, _ = _get(server, "/shop/bijoux")
    assert status == "302 Found"
    assert headers["Location"].startswith("/TouchHub?shop=bijoux")


@pytest.mark.parametrize(
    "path, query",
    [("/", ""), ("/colors", ""), ("/machine", ""), ("/categories", ""), ("/hideconfig", ""),
     ("/ABox", ""), ("/ABox", "render=1")],
)
def test_response_headers_are_not_shared(server: BServer, path: str, query: str) -> None:
    """WSGI servers append to the header list (wsgiref adds Content-Length): each
    response needs its own list, or the next page is sent with a stale length."""
    seen: list[list[tuple[str, str]]] = []
    environ: dict[str, Any] = {
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "wsgi.file_wrapper": lambda f, n: [f.read()],
        "wsgi.url_scheme": "http",
        "HTTP_HOST": "localhost",
        "HTTP_ACCEPT_LANGUAGE": "en",
    }

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        seen.append(headers)
        headers.append(("Content-Length", "1"))  # what wsgiref does to the list

    for _ in range(2):
        server.serve(environ, start_response)
    assert seen[0] is not seen[1]
    assert sum(name == "Content-Length" for name, _ in seen[1]) == 1


def test_hub_has_search_and_category_titles(server: BServer) -> None:
    _, _, body = _get(server, "/", "language=fr")
    assert b'id="th-search"' in body
    assert b'<h2 class="th-panel-title">' in body


def test_sidebar_toggle_only_on_hub(server: BServer) -> None:
    for path in ("/colors", "/machine", "/ABox"):
        _, _, body = _get(server, path)
        assert b"th-sidebar-toggle" not in body
        assert b'id="th-search"' not in body
    _, _, body = _get(server, "/")
    assert b"th-sidebar-toggle" in body


def test_machine_page_has_materials_editor(server: BServer) -> None:
    _, _, body = _get(server, "/machine", "language=fr")
    assert b"/materials_editor.js" in body
    assert b'id="material-editor"' in body
    assert b'id="material-editor-row"' in body
    assert "Modifier les matériaux et les prix".encode() in body


@pytest.mark.parametrize(
    "query, title, section",
    [
        ("language=fr", "Mémo laser", 'id="ordre-de-passage"'),
        ("language=en", "Laser memo", 'id="order-of-operations"'),
        ("language=de", "Laser-Merkblatt", 'id="order-of-operations"'),  # no German text: English memo
    ],
)
def test_memo_page(server: BServer, query: str, title: str, section: str) -> None:
    status, _, body = _get(server, "/memo", query)
    text = body.decode()
    assert status == "200 OK"
    assert f"<title>{title}" in text
    assert section in text
    assert 'class="memo-toc"' in text and "<table>" in text
    assert "href=\"memo?" + query + '"' in _get(server, "/", query)[2].decode()


def test_miniature_lines_page_lists_typical_heights(server: BServer) -> None:
    status, _, body = _get(server, "/miniaturelines", "language=fr")
    text = body.decode()
    assert status == "200 OK"
    assert 'data-height="1.35"' in text and "Nain" in text
    # The same catalogue under the height field and in the guide on the side.
    assert '<option value="0-4" data-height="1.35">Nain – 1.35 m</option>' in text
    assert 'data-height="1.35" data-index="0-4"' in text
    assert "Chat (au garrot) – 0.25 m" in text and "Gros chien (au garrot) – 0.75 m" in text
    assert 'id="ml-feet"' not in text  # the feet line is always there, no switch
    assert '"ground":"#ff8000"' in text


def test_miniature_lines_page_offers_the_workshop_artwork(server: BServer) -> None:
    page = _get(server, "/miniaturelines", "language=en")[2].decode()
    assert re.search(r'<option value="character/lofi-layers/dragon"[^>]*>(✓ )?Dragon – LoFi Layers</option>', page)
    assert ('<option value="pet/test/test-pet" data-kind="pet" data-artist="test" data-done="1">'
            '✓ Test Pet – Example artist</option>') in page
    # Filters: one entry per artist, and the kind
    assert '<option value="lofi-layers">LoFi Layers</option>' in page
    assert '<option value="test">Example artist</option>' in page
    assert 'id="ml-kind-filter"' in page
    assert all(f'<option value="{value}">' in page for value in ("all", "todo", "done"))  # the filter

    for reference in ("character/lofi-layers/dragon", "character/dragon"):  # the older form too
        status, headers, body = _get(server, "/miniaturelines", "art=" + reference)
        assert status == "200 OK" and headers["Content-type"] == "image/svg+xml"
        assert b"<svg" in body[:300]


@pytest.mark.parametrize("reference", [
    "character/nope", "base/wood", "base/lofi-layers/wood", "character/../../../../pyproject", "character/",
    "/dragon", "dragon", "character/lofi-layers/../test/test-human", "character/nobody/dragon",
])
def test_miniature_lines_artwork_stays_in_its_folders(server: BServer, reference: str) -> None:
    status, _, body = _get(server, "/miniaturelines", "art=" + reference)
    assert status == "404 Not Found" and body == b"Unknown artwork"


def test_artwork_names_are_translated(server: BServer) -> None:
    """Names of the artwork come from the names.json dictionaries and are translated."""
    page = _get(server, "/miniaturelines", "language=fr")[2].decode()
    assert re.search(r'<option value="character/lofi-layers/dwarf-cleric"[^>]*>(✓ )?Clerc nain – LoFi Layers</option>', page)
    form = _get(server, "/MiniatureWorkshop", "language=fr")[2].decode()
    assert re.search(r'<option value="lofi-layers/forset-druid"[^>]*>Druide de la forêt</option>', form)
    english = _get(server, "/MiniatureWorkshop", "language=en")[2].decode()
    assert re.search(r'<option value="lofi-layers/forset-druid"[^>]*>Forest Druid</option>', english)


def test_artist_drop_down_carries_the_translated_profile(server: BServer) -> None:
    form = _get(server, "/MiniatureWorkshop", "language=fr")[2].decode()
    option = re.search(r'<option value="lofi-layers"[^>]*data-info="([^"]*)"[^>]*>LoFi Layers</option>', form)
    assert option is not None
    info = json.loads(html.unescape(option.group(1)))
    assert info["name"] == "LoFi Layers" and info["links"]["Patreon"].startswith("https://")
    english = next(a for a in discover_artists() if a.slug == "lofi-layers")
    assert info["bio"] and info["bio"] != english.bio  # translated


def test_preview_render_can_be_reused_by_the_browser(server: BServer) -> None:
    """The page asks for the same preview several times: only the first one reaches the server."""
    _, preview, _ = _get(server, "/ABox", "render=4")
    _, download, _ = _get(server, "/ABox", "render=2")
    assert preview.get("Cache-Control") == "private, max-age=60"
    assert "Cache-Control" not in download


def test_downloaded_file_is_named_after_the_miniature(server: BServer) -> None:
    """A miniature downloads as "<main character>-<date>.svg", other generators under their name."""
    _, box, _ = _get(server, "/ABox", "render=2")
    assert box["Content-Disposition"] == 'attachment; filename="ABox.svg"'
    _, miniature, _ = _get(server, "/MiniatureWorkshop",
                           "render=2&Character_resource=lofi-layers/dwarf-cleric&Pet_resource=none&language=fr")
    assert re.fullmatch(r'attachment; filename="Clerc-nain-\d{4}-\d{2}-\d{2}\.svg"', miniature["Content-Disposition"])


def test_artist_step_uses_the_galleries_of_the_build(tmp_path: Path) -> None:
    """With pre-rendered patchworks in the static folder, the page names them; without, it renders live."""
    assert "data-artist-galleries" not in _get(BServer(static_path=str(tmp_path)), "/MiniatureWorkshop")[2].decode()
    (tmp_path / "artist-galleries").mkdir()
    for name in ("lofi-layers-0.svg", "lofi-layers-1.svg", "notes.txt"):
        (tmp_path / "artist-galleries" / name).write_text("<svg/>")
    server = BServer(static_path=str(tmp_path))
    form = re.search(r'<form id="arguments"[^>]*data-artist-galleries="([^"]*)"',
                     _get(server, "/MiniatureWorkshop")[2].decode())
    assert form is not None
    assert json.loads(html.unescape(form.group(1))) == {
        "lofi-layers": ["static/artist-galleries/lofi-layers-0.svg", "static/artist-galleries/lofi-layers-1.svg"]}
    assert "data-artist-galleries" not in _get(server, "/ABox")[2].decode()
