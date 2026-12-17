"""Short links of a configuration, and several configurations in one file (batch)."""
from __future__ import annotations

import io
import json
import re
import xml.etree.ElementTree as ET
from typing import Any

import pytest

from boxes.batch import pack_batch, parse_card
from boxes.scripts.boxesserver import BServer, short_query

SVG_NS = "{http://www.w3.org/2000/svg}"


def _card(width: float, height: float) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" '
            f'viewBox="0.0 0.0 {width} {height}"><g id="p-0"><path d="M 0 0 L {width} {height}"/></g></svg>')


def _call(server: BServer, path: str, query: str, body: bytes | None = None) -> tuple[str, dict[str, str], bytes]:
    captured: dict[str, Any] = {}
    environ: dict[str, Any] = {
        "PATH_INFO": path, "QUERY_STRING": query, "wsgi.url_scheme": "http",
        "HTTP_HOST": "localhost", "HTTP_ACCEPT_LANGUAGE": "en",
        "wsgi.file_wrapper": lambda f, n: [f.read()],
        "CONTENT_LENGTH": str(len(body or b"")), "wsgi.input": io.BytesIO(body or b""),
    }

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"], captured["headers"] = status, dict(headers)

    result = server.serve(environ, start_response)
    return captured["status"], captured["headers"], b"".join(result)


@pytest.fixture(scope="module")
def server() -> BServer:
    return BServer()


def test_short_query_keeps_what_differs() -> None:
    query = "a=1&b=2&render=4&language=fr&color_etching=%2300f&c=3"
    assert short_query(query, {"a": 1}, always={"c"}) == "a=1&language=fr&color_etching=%2300f&c=3"
    assert short_query(query, {"a": 1, "b": 2}, never={"b"}) == "a=1&language=fr&color_etching=%2300f"


def test_short_query_of_a_page(server: BServer) -> None:
    status, _, body = _call(server, "/ABox", "x=100&y=100&h=50&thickness=3.0&render=5")
    assert status == "200 OK"
    kept = dict(arg.split("=") for arg in body.decode().split("&"))
    assert set(kept) <= {"x", "y", "h", "thickness"}
    assert "thickness" not in kept  # 3.0 is the default


def test_image_suffix_gives_the_svg(server: BServer) -> None:
    status, headers, body = _call(server, "/ABox", "x=80&image")
    assert status == "200 OK"
    assert headers["Content-type"].startswith("image/svg+xml")
    assert b"<svg" in body


def test_pack_batch_lays_cards_on_plates() -> None:
    svg = pack_batch([_card(100, 80)] * 7, 297, 210)
    root = ET.fromstring(svg)
    plates = root.findall(f"{SVG_NS}rect")
    cards = root.findall(f"{SVG_NS}g")
    assert len(cards) == 7
    assert len(plates) == 2  # 6 cards of 100 x 80 fit on an A4 plate: 4, and 2 turned
    ids = [e.get("id") for e in root.iter() if e.get("id")]
    assert len(ids) == len(set(ids))


def test_pack_batch_turns_a_card_that_only_fits_turned() -> None:
    root = ET.fromstring(pack_batch([_card(150, 250)], 297, 210))
    assert "rotate(90)" in root.find(f"{SVG_NS}g").get("transform")  # type: ignore[union-attr]


def test_pack_batch_refuses_a_card_larger_than_the_plate() -> None:
    with pytest.raises(ValueError, match="larger than the plate"):
        pack_batch([_card(300, 300)], 297, 210)


def test_parse_card_reads_the_viewbox() -> None:
    card = parse_card(_card(12.5, 7))
    assert (card.width, card.height) == (12.5, 7)


def test_batch_endpoint(server: BServer) -> None:
    body = json.dumps({"cards": ["x=50&y=50&h=30", "x=60&y=40&h=20&language=fr"], "w": 400, "h": 300}).encode()
    status, headers, svg = _call(server, "/ABox", "render=6", body)
    assert status == "200 OK", svg[:200]
    assert re.match(r'attachment; filename="Batch-\d{4}-\d{2}-\d{2}\.svg"', headers["Content-Disposition"])
    assert len(ET.fromstring(svg).findall(f"{SVG_NS}g")) == 2


def test_batch_endpoint_reports_a_bad_card(server: BServer) -> None:
    body = json.dumps({"cards": ["x=50&nonsense=1"]}).encode()
    status, _, text = _call(server, "/ABox", "render=6", body)
    assert status == "400 Bad Request"
    assert b"nonsense" in text
