"""Jinja2 setup of the web UI: autoescape, strict variables, translations."""
from __future__ import annotations

import gettext

import pytest
from jinja2 import UndefinedError
from markupsafe import Markup

from boxes.scripts.pages.templating import environment


def _render(source: str, **context: object) -> str:
    return environment().from_string(source).render(**context)


def _render_page(header: object, **context: object) -> str:
    from boxes.scripts.boxesserver import BServer

    body = BServer().render_template(
        "machine.html",
        gettext.NullTranslations(),
        page_css="machine",
        header=header,
        home_url="TouchHub",
        **context,
    )
    return b"".join(body).decode()


def test_html_templates_escape_plain_strings() -> None:
    rendered = _render_page('<img src=x onerror="alert(1)">')
    assert '<img src=x onerror="alert(1)">' not in rendered
    assert "&lt;img src=x onerror=&#34;alert(1)&#34;&gt;" in rendered


def test_tojson_is_safe_inside_script() -> None:
    from boxes.scripts.boxesserver import BServer

    body = b"".join(BServer().render_template(
        "machine.html",
        gettext.NullTranslations(),
        page_css="machine",
        header=Markup(""),
        home_url="</script><script>alert(1)</script>",
    )).decode()
    assert "</script><script>alert(1)" not in body


def test_markup_is_not_escaped() -> None:
    rendered = _render("{% autoescape true %}{{ value }}{% endautoescape %}", value=Markup("<b>ok</b>"))
    assert rendered == "<b>ok</b>"


def test_missing_variable_raises() -> None:
    with pytest.raises(UndefinedError):
        _render("{{ missing }}")


def test_page_templates_translate_with_underscore() -> None:
    from boxes.scripts.boxesserver import BServer

    server = BServer()
    translations = gettext.NullTranslations()
    body = b"".join(server.render_template(
        "hideconfig.html",
        translations,
        page_css="hideconfig",
        header=Markup("<header></header>"),
    )).decode()
    assert body.startswith("<!DOCTYPE html>")
    assert '<body class="touch-hideconfig">' in body
    assert "What is this page?" in body


def _serve(path: str, query: str = "") -> str:
    from boxes.scripts.boxesserver import BServer

    env = {"PATH_INFO": path, "QUERY_STRING": query, "wsgi.url_scheme": "http",
           "HTTP_HOST": "localhost", "HTTP_ACCEPT_LANGUAGE": "en"}
    return b"".join(BServer().serve(env, lambda status, headers: None)).decode()


def test_header_escapes_back_url() -> None:
    from boxes.scripts.boxesserver import BServer

    header = BServer()._touch_header_html(gettext.NullTranslations(), back_url="x'\"><script>", back_icon_only=True)
    assert "<script>" not in header.split("</script>", 1)[1]
    assert "&#34;&gt;&lt;script&gt;" in header


def test_generator_page_escapes_form_values() -> None:
    body = _serve("/ABox", 'x=1"><script>alert(1)</script>')
    assert '"><script>alert(1)' not in body
    assert "&lt;script&gt;alert(1)" in body


def test_generator_page_lists_presets_and_tabs() -> None:
    body = _serve("/SlidingLidBox")
    assert "var GENERATOR_TEMPLATES=[{" in body
    assert 'id="template-select"' in body
    assert "switchTab(event,'configuration')" in body
    assert body.count('<table role="presentation"') >= 2


def test_error_page_escapes_message() -> None:
    body = _serve("/ABox", "render=1&x=<b>bad</b>")
    assert "<b>bad</b>" not in body
    assert "An error occurred!" in body
