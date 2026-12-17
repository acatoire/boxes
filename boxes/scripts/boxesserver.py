#!/usr/bin/env python3
# Copyright (C) 2016-2017 Florian Festi
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program.  If not, see <http://www.gnu.org/licenses/>.
from __future__ import annotations

import argparse
import gettext
import html
import inspect
import io
import json
import mimetypes
import os.path
import re
import sys
import threading
import time
import traceback
from email.utils import formatdate, parsedate_to_datetime
from pathlib import Path
from typing import Any, NoReturn
from urllib.parse import quote, unquote_plus
from wsgiref.simple_server import make_server

import qrcode

try:
    import boxes.generators
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(os.path.realpath(__file__)), "../.."))
    import boxes.generators
import boxes
import boxes.batch

from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.categories import CategoriesUIMixin
from boxes.scripts.pages.colors import ColorsUIMixin
from boxes.scripts.pages.errors import ErrorPagesMixin
from boxes.scripts.pages.generator import GeneratorUIMixin
from boxes.scripts.pages.hide_config import HideConfigUIMixin
from boxes.scripts.pages.hub import HubPageMixin
from boxes.scripts.pages.machine import MachineUIMixin
from boxes.scripts.pages.memo import MemoUIMixin
from boxes.scripts.pages.miniature_lines import MiniatureLinesUIMixin


class FileChecker(threading.Thread):
    def __init__(self, files=[], checkmodules: bool = True) -> None:
        super().__init__()
        self.checkmodules = checkmodules
        self.timestamps = {}
        self._stopped = False
        for path in files:
            self.timestamps[path] = os.stat(path).st_mtime
        if checkmodules:
            self._addModules()

    def _addModules(self) -> None:
        for name, module in sys.modules.items():
            path = getattr(module, "__file__", None)
            if not path:
                continue
            if path not in self.timestamps:
                self.timestamps[path] = os.stat(path).st_mtime

    def filesOK(self) -> bool:
        if self.checkmodules:
            self._addModules()
        for path, timestamp in self.timestamps.items():
            try:
                if os.stat(path).st_mtime != timestamp:
                    return False
            except FileNotFoundError:
                return False
        return True

    def run(self) -> None:
        while not self._stopped:
            if not self.filesOK():
                os.execl(sys.executable, "python", __file__, *sys.argv[1:])
            time.sleep(1)

    def stop(self) -> None:
        self._stopped = True


def filter_url(url: str, non_default_args: Any) -> str:
    if len(url) == 0:
        return ""
    try:
        base, args_str = url.split("?")
    except ValueError:
        return ""
    new_args = []
    args_to_ignore = {"qr_code", "format"}
    for arg in args_str.split("&"):
        a, *_ = arg.split("=")
        if a.strip() in args_to_ignore:
            continue
        if a in non_default_args:
            new_args.append(arg)
    return f"{base}?{'&'.join(new_args)}" if new_args else base


def short_query(query_string: str, non_default_args: Any,
                always: set[str] | None = None, never: set[str] | None = None) -> str:
    """The query of a generator page reduced to what differs from the defaults.

    Keeps the language and the color overrides (they change the file), drops
    what only says how to answer (render, format…). *always* and *never* come
    from ``Boxes.link_args()``. Opening the generator with it gives the same
    configuration; adding ``&image`` gives its svg.
    """
    always, never = always or set(), never or set()
    kept = []
    for arg in query_string.split("&"):
        key = unquote_plus(arg.split("=")[0]).strip()
        if key in never:
            continue
        if key in non_default_args or key in always or key == "language" or key.startswith("color_"):
            kept.append(arg)
    return "&".join(kept)


MAX_BATCH_CARDS = 30  # rendering takes up to ~1 s a card


class ArgumentParserError(Exception):
    pass


class ThrowingArgumentParser(boxes.args.BoxesArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise ArgumentParserError(message)


# Evil hack
boxes.ArgumentParser = ThrowingArgumentParser  # type: ignore


# Compiled translations: the source checkout first (locale/ next to the boxes
# package), then the share/locale installed by setup.py, then the system one.
LOCALE_DIRS: tuple[Path, ...] = tuple(dict.fromkeys(
    Path(d) for d in (
        Path(boxes.__file__).resolve().parent.parent / "locale",
        Path(sys.prefix) / "share" / "locale",
        gettext._default_localedir,  # type: ignore[attr-defined]
    )
))

# Browser caching of static files: pictures for a day, the rest revalidated on each use.
STATIC_CACHE_IMAGES = "public, max-age=86400"
STATIC_CACHE_OTHER = "no-cache"


class BServer(
    HubPageMixin,
    GeneratorUIMixin,
    ColorsUIMixin,
    MachineUIMixin,
    CategoriesUIMixin,
    HideConfigUIMixin,
    MemoUIMixin,
    MiniatureLinesUIMixin,
    ErrorPagesMixin,
):
    """WSGI application that serves the Boxes.py web UI.

    This class handles routing, static files and rendering; the HTML of each
    page comes from a mixin in :mod:`boxes.scripts.pages`:

    * ``base``        – template rendering (``render_template``, ``render_fragment``)
    * ``header``      – header bar shared by every page
    * ``hub``         – home page (``/``, ``/TouchHub``) with the welcome modal
    * ``generator``   – generator form and preview (``/<GeneratorName>``)
    * ``colors``, ``machine``, ``categories``, ``hide_config`` – settings pages
    * ``memo``        – laser memo (``/memo``)
    * ``miniature_lines`` – add technical lines to a miniature svg (``/miniaturelines``)
    * ``errors``      – HTML and SVG error pages
    """

    lang_re = re.compile(r"([a-z]{2,3}(-[-a-zA-Z0-9]*)?)\s*(;\s*q=(\d\.?\d*))?")

    def __init__(
        self,
        url_prefix: str = "",
        static_url: str = "static",
        static_path: str = "../static/",
        legal_url: str = "",
        deploy_fingerprint: str = "",
    ) -> None:
        self.boxes = {
            b.__name__: b
            for b in boxes.generators.getAllBoxGenerators().values()
            if b.webinterface
        }
        self.groups = boxes.generators.ui_groups
        self.groups_by_name = boxes.generators.ui_groups_by_name

        for name, box in self.boxes.items():
            box.UI = "web"
            self.groups_by_name.get(box.ui_group, self.groups_by_name["Misc"]).add(box)

        # Build map: "ClassName.jpg" / "ClassName-thumb.jpg" → Path next to generator
        self._samples_map: dict[str, Path] = {}
        for cls_name, cls in self.boxes.items():
            try:
                gen_file = Path(inspect.getfile(cls))
            except TypeError:
                continue
            # New layout: source is xxx/__init__.py → images use the folder name
            if gen_file.name == "__init__.py":
                stem = gen_file.parent.name
                folder = gen_file.parent
            else:
                stem = gen_file.stem
                folder = gen_file.parent
            self._samples_map[f"{cls_name}.jpg"] = folder / f"{stem}.jpg"
            self._samples_map[f"{cls_name}-thumb.jpg"] = folder / f"{stem}-thumb.jpg"
            # Extra photos referenced from descriptions: <stem>-2.jpg → ClassName-2.jpg
            if gen_file.name == "__init__.py":
                for extra in folder.glob(f"{stem}-[0-9]*.jpg"):
                    suffix = extra.name[len(stem):]
                    self._samples_map[f"{cls_name}{suffix}"] = extra

        if os.path.isabs(static_path):
            self.staticdir = static_path
        else:
            self.staticdir = os.path.join(os.path.dirname(__file__), "../static/")
            if not os.path.isdir(self.staticdir):
                self.staticdir = os.path.join(
                    os.path.dirname(__file__), "..", "../static/"
                )

        self._languages: list[str] | None = None
        self._cache: dict[Any, Any] = {}
        self.url_prefix = url_prefix
        self.static_url = static_url
        self.legal_url = legal_url
        self.deploy_fingerprint = deploy_fingerprint

    #  Language helpers

    def getLanguages(self, domain: str | None = None, localedir: str | None = None) -> list[str]:
        if self._languages is not None:
            return self._languages
        languages: set[str] = set()
        for directory in LOCALE_DIRS:
            languages.update(p.parts[-3] for p in directory.glob("*/LC_MESSAGES/boxes.py.mo"))
        self._languages = sorted(languages)
        return self._languages

    @staticmethod
    def _translation(languages: list[str]) -> gettext.NullTranslations:
        """Translations of the first of *languages* found in LOCALE_DIRS (NullTranslations if none)."""
        for directory in LOCALE_DIRS:
            try:
                return gettext.translation("boxes.py", localedir=str(directory), languages=languages)
            except OSError:
                pass
        return gettext.NullTranslations()

    def getLanguage(self, args: list[str], accept_language: str) -> Any:
        lang = None
        langs: list[tuple[float, str]] = []

        for i, arg in enumerate(args):
            if arg.startswith("language="):
                lang = arg[len("language="):]
                del args[i]
                break
        # Ignore the literal string "None" that legacy forms could emit
        # when lang_name was Python None and got rendered into the hidden input.
        if lang == "None":
            lang = None
        if lang and lang in self.getLanguages():
            return self._translation([lang])

        for l in accept_language.split(","):
            m = self.lang_re.match(l.strip())
            if m:
                langs.append((float(m.group(4) or 1.0), m.group(1)))
        langs.sort(reverse=True)
        lang_list = [l[1].replace("-", "_") for l in langs]
        return self._translation(lang_list)

    #  Static file serving

    @staticmethod
    def _file_inside(root: str, relative: str) -> str | None:
        """Return the path of *relative* under *root* if it is an existing file
        that stays inside *root* once resolved (no ``..`` or symlink escape),
        else ``None``."""
        base = Path(root).resolve()
        candidate = (base / relative).resolve()
        if not candidate.is_relative_to(base) or not candidate.is_file():
            return None
        return str(candidate)

    @staticmethod
    def _not_found(start_response: Any) -> list[bytes]:
        start_response("404 Not Found", [("Content-type", "text/plain")])
        return [b"Not found"]

    def serveStatic(self, environ: dict, start_response: Any) -> Any:
        filename = environ["PATH_INFO"][len("/static/"):]
        path: str | None

        if filename.startswith("samples/"):
            basename = filename[len("samples/"):]
            gen_path = self._samples_map.get(basename)
            if gen_path is not None and gen_path.exists():
                path = str(gen_path)
            else:
                path = self._file_inside(self.staticdir, filename)
                if path is None and basename.endswith("-thumb.jpg"):
                    path = self._file_inside(self.staticdir, "needs-image.png")
        elif re.fullmatch(r"[a-zA-Z0-9_/.-]+\.[a-zA-Z0-9]+", filename):
            path = self._file_inside(self.staticdir, filename)
        else:
            path = None

        if path is None:
            return self._not_found(start_response)

        type_, encoding = mimetypes.guess_type(filename)
        if encoding is None:
            encoding = "utf-8"
        is_image = type_ is not None and "image" in type_ and type_ != "image/svg+xml"
        # Let the browser keep what it has. Pictures (thumbnails, photos)
        # are reused for a day; scripts and styles are checked on every use,
        # so a new version shows at once, but only sent again when changed.
        modified = int(os.path.getmtime(path))
        headers = [
            ("Content-type", type_ if is_image else f"{type_}; charset={encoding}"),
            ("Last-Modified", formatdate(modified, usegmt=True)),
            ("Cache-Control", STATIC_CACHE_IMAGES if is_image else STATIC_CACHE_OTHER),
        ]
        if self._not_modified(environ.get("HTTP_IF_MODIFIED_SINCE"), modified):
            start_response("304 Not Modified", headers[1:])
            return [b""]
        start_response("200 OK", headers)
        return environ["wsgi.file_wrapper"](open(path, "rb"), 512 * 1024)

    @staticmethod
    def _not_modified(if_modified_since: str | None, modified: int) -> bool:
        """True when the copy the browser has (``If-Modified-Since``) is still current."""
        if not if_modified_since:
            return False
        try:
            return modified <= parsedate_to_datetime(if_modified_since).timestamp()
        except (TypeError, ValueError):
            return False

    def getURL(self, environ: dict) -> str:
        url = environ["wsgi.url_scheme"] + "://"
        if environ.get("HTTP_HOST"):
            url += environ["HTTP_HOST"]
        else:
            url += environ["SERVER_NAME"]
            scheme = environ["wsgi.url_scheme"]
            port = environ["SERVER_PORT"]
            if (scheme == "https" and port != "443") or (scheme == "http" and port != "80"):
                url += ":" + port
        url += quote(self.url_prefix)
        url += quote(environ.get("SCRIPT_NAME", ""))
        url += quote(environ.get("PATH_INFO", ""))
        if environ.get("QUERY_STRING"):
            url += "?" + environ["QUERY_STRING"]
        return url

    def serveFonts(self, environ: dict, start_response: Any) -> Any:
        """Serve font files from the boxes Python package fonts directory.

        fonts.css uses relative paths ``../boxes/fonts/…`` which browsers
        resolve as ``/boxes/fonts/…``.  This handler maps those requests to
        the actual ``boxes/fonts/`` directory inside the package.
        """
        rel = environ["PATH_INFO"][len("/boxes/fonts/"):]
        fonts_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fonts")
        path = None
        if re.fullmatch(r"[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+", rel):
            path = self._file_inside(fonts_dir, rel)
        if path is None:
            return self._not_found(start_response)
        type_, encoding = mimetypes.guess_type(rel)
        ct = type_ or "application/octet-stream"
        start_response("200 OK", [
            ("Content-type", ct),
            ("Cache-Control", "public, max-age=86400"),
        ])
        return environ["wsgi.file_wrapper"](open(path, "rb"), 512 * 1024)

    #  Batch: several configurations of one generator in one file

    def serveBatch(self, environ: dict, start_response: Any, box_cls: Any, lang: Any) -> list[bytes]:
        """POST {"cards": [query, …], "w": mm, "h": mm}: the svg of every card
        (the query of a generator page each) laid out on plates of w × h."""
        _ = lang.gettext
        text_headers = [("Content-type", "text/plain; charset=utf-8"), ("X-Robots-Tag", "noindex,nofollow")]
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
            body = json.loads(environ["wsgi.input"].read(min(length, 1_000_000)) or b"{}")
            queries = [str(q) for q in body.get("cards", [])]
            if len(queries) > MAX_BATCH_CARDS:
                raise ValueError(_("At most %d pieces in a batch") % MAX_BATCH_CARDS)
            plate_w, plate_h = float(body.get("w", 297)), float(body.get("h", 210))
            data = boxes.batch.pack_batch([_render_query(box_cls, lang, q) for q in queries],
                                          plate_w, plate_h)
        except (ValueError, TypeError, ArgumentParserError) as e:
            start_response("400 Bad Request", text_headers)
            return [str(e).encode()]
        except Exception as e:
            traceback.print_exc()
            start_response("500 Internal Server Error", text_headers)
            return [str(e).encode()]
        filename = f"{boxes.file_slug(_('Batch'))}-{time.strftime('%Y-%m-%d')}.svg"
        start_response("200 OK", [("Content-type", "image/svg+xml; charset=utf-8"),
                                  ("Content-Disposition", f'attachment; filename="{filename}"'),
                                  ("X-Robots-Tag", "noindex,nofollow")])
        return [data.encode()]

    #  Main WSGI dispatcher

    def serve(self, environ: dict, start_response: Any) -> Any:
        if environ["PATH_INFO"] == "favicon.ico":
            environ["PATH_INFO"] = "/static/favicon.ico"
        if environ["PATH_INFO"].startswith("/static/"):
            return self.serveStatic(environ, start_response)
        # fonts.css references ../boxes/fonts/… which browsers resolve as /boxes/fonts/…
        if environ["PATH_INFO"].startswith("/boxes/fonts/"):
            return self.serveFonts(environ, start_response)

        status = "200 OK"
        headers = list(HTML_HEADERS)

        name = environ["PATH_INFO"][1:]
        args = [unquote_plus(arg) for arg in environ.get("QUERY_STRING", "").split("&")]
        render = "0"
        for arg in args:
            if arg.startswith("render="):
                render = arg[len("render="):]
        # "&image" at the end of a generator link: its svg, as the preview gets it.
        if "image" in args:
            args = [arg for arg in args if arg != "image"]
            render = "4"

        if not self.legal_url:
            host = environ.get("HTTP_HOST", "") or environ.get("SERVER_NAME", "")
            if host == "boxes.hackerspace-bamberg.de":
                self.legal_url = "https://www.hackerspace-bamberg.de/Datenschutz"

        lang = self.getLanguage(args, environ.get("HTTP_ACCEPT_LANGUAGE", ""))

        #  Route: /shop/<id> friendly redirect → TouchHub?shop=<id>
        if name.startswith("shop/"):
            shop_id = name[len("shop/"):]
            lang_name = lang.info().get("language", None)
            qs = f"shop={quote(shop_id)}"
            if lang_name:
                qs += f"&language={quote(lang_name)}"
            start_response("302 Found", [("Location", f"{self.url_prefix}/TouchHub?{qs}")])
            return [b""]

        #  Route: hub / gallery
        if not name:
            return self.serveTouchHub(environ, start_response, lang)

        if name == "TouchHub":
            return self.serveTouchHub(environ, start_response, lang)

        if name == "colors":
            return self.serveColors(environ, start_response, lang)

        if name == "machine":
            return self.serveMachine(environ, start_response, lang)

        if name == "hideconfig":
            return self.serveHideConfig(environ, start_response, lang)

        if name == "memo":
            return self.serveMemo(environ, start_response, lang)

        if name == "miniaturelines":
            return self.serveMiniatureLines(environ, start_response, lang)

        if name == "categories":
            return self.serveCategorySettings(environ, start_response, lang)

        #  Route: unknown name (including the former /Menu and /Gallery
        #  pages) → redirect to the hub, keeping the language
        box_cls = self.boxes.get(name, None)
        if not box_cls:
            lang_name = lang.info().get("language", None)
            location = f"{self.url_prefix}/TouchHub"
            if lang_name:
                location += f"?language={quote(lang_name)}"
            start_response("302 Found", [("Location", location)])
            return [b""]

        #  Route: generator page
        box = box_cls()
        box.translations = lang

        if render == "6":
            return self.serveBatch(environ, start_response, box_cls, lang)

        if render == "0":
            defaults: dict[str, str] = {}
            for a in args:
                kv = a.split("=")
                if len(kv) == 2:
                    k, v = kv
                    defaults[k] = html.escape(v, True)
            start_response(status, headers)
            lang_name = lang.info().get("language", None)
            langparam = f"?language={lang_name}" if lang_name else ""
            referer = environ.get("HTTP_REFERER", "")
            if "/categories" in referer:
                back_url = f"categories{langparam}"
            else:
                back_url = f"TouchHub{langparam}"
            return self.genTouchArgs(name, box, lang, "./" + name, defaults=defaults, back_url=back_url)

        #  Render / download / QR
        args = [
            "--" + arg
            for arg in args
            if not arg.startswith("render=") and not arg.startswith("color_")
        ]
        raw_args_full = [unquote_plus(a) for a in environ.get("QUERY_STRING", "").split("&")]
        color_overrides: dict[str, str] = {}
        for arg in raw_args_full:
            if arg.startswith("color_"):
                role, _, hex_val = arg[len("color_"):].partition("=")
                role = role.upper()
                if role and hex_val:
                    color_overrides[role] = hex_val

        try:
            box.parseArgs(args)
        except ArgumentParserError as e:
            if render == "4":
                start_response(status, list(box.formats.http_headers["svg"]))
                return self.genPageErrorSVG(name, e, lang)
            start_response(status, headers)
            return self.genPageError(name, e, lang)

        if render == "5":
            # The short query of this configuration, for the page's address and links.
            start_response(status, [("Content-type", "text/plain; charset=utf-8"),
                                    ("X-Robots-Tag", "noindex,nofollow")])
            return [short_query(environ.get("QUERY_STRING", ""), box.non_default_args,
                                *box.link_args()).encode()]

        try:
            box.metadata["url"] = self.getURL(environ)
            box.metadata["url_short"] = filter_url(
                str(box.metadata["url"]), box.non_default_args
            )
            from boxes.Color import Color as _Color

            # open() sets the initial pen color from Color.OUTER_CUT, so
            # overrides must be applied *before* open() runs. The context
            # manager restores the defaults even if a value is invalid.
            with _Color.overridden(color_overrides):
                box.open()
                box.render()
            data = box.close()
        except Exception as e:
            if not isinstance(e, ValueError):
                print("Exception during rendering:")
                traceback.print_exc()
            if render == "4" and isinstance(e, ValueError):
                start_response(status, list(box.formats.http_headers["svg"]))
                return self.genPageErrorSVG(name, e, lang)
            start_response("500 Internal Server Error", headers)
            return self.genPageError(name, e, lang)

        box_format: str = getattr(box, "format", "svg")
        http_headers = box.formats.http_headers.get(
            box_format, [("Content-type", "application/unknown; charset=utf-8")]
        )[:]
        http_headers.append(("X-Robots-Tag", "noindex,nofollow"))

        if render == "3":
            start_response(status, [("Content-type", "image/png"), ("X-Robots-Tag", "noindex,nofollow")])
            return (get_qrcode(str(box.metadata.get("url_short", "")), "png"),)

        if box_format != "svg" or render == "2":
            ext = box_format if box_format != "svg_Ponoko" else "svg"
            http_headers.append(
                ("Content-Disposition", f'attachment; filename="{boxes.file_slug(box.fileName()) or name}.{ext}"')
            )
        if render == "4":
            # The page asks for its preview more than once (image, parts list):
            # let the browser answer the repeats itself for a short while.
            http_headers.append(("Cache-Control", "private, max-age=60"))
        start_response(status, http_headers)
        return environ["wsgi.file_wrapper"](data, 512 * 1024)


def _render_query(box_cls: Any, lang: Any, query_string: str) -> bytes:
    """The svg of one configuration of *box_cls*, given as the query of its page."""
    args: list[str] = []
    color_overrides: dict[str, str] = {}
    for arg in (unquote_plus(a) for a in query_string.split("&") if a):
        if arg.startswith("color_"):
            role, _, hex_val = arg[len("color_"):].partition("=")
            if role and hex_val:
                color_overrides[role.upper()] = hex_val
        elif not arg.startswith(("render=", "format=", "language=")) and arg != "image":
            args.append("--" + arg)
    box = box_cls()
    box.translations = lang
    box.parseArgs(args + ["--format=svg"])
    from boxes.Color import Color as _Color
    with _Color.overridden(color_overrides):
        box.open()
        box.render()
    return box.close().getvalue()


def get_qrcode(url: str, format: str) -> bytes:
    img = qrcode.make(url or "no url")
    image_bytes = io.BytesIO()
    img.save(image_bytes, format=format)
    return image_bytes.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--url_prefix", default="", help="URL path to Boxes.py instance")
    parser.add_argument("--static_url", default="static", help="URL of static content")
    parser.add_argument("--static_path", default="../static/", help="location of static content on disk")
    parser.add_argument("--legal_url", default="", help="URL of legal web page")
    args = parser.parse_args()

    boxserver = BServer(
        url_prefix=args.url_prefix,
        static_url=args.static_url,
        static_path=args.static_path,
        deploy_fingerprint=os.environ.get("BOXES_DEPLOY_FINGERPRINT", ""),
    )

    fc = FileChecker()
    fc.start()

    httpd = make_server(args.host, args.port, boxserver.serve)
    print(f"BoxesServer serving on http://{args.host if args.host else '*'}:{args.port}/...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        fc.stop()
    httpd.server_close()
    print("BoxesServer stops.")


if __name__ == "__main__":
    main()
else:
    static_url = os.environ.get("STATIC_URL", "https://florianfesti.github.io/boxes/static")
    boxserver = BServer(
        static_url=static_url,
        deploy_fingerprint=os.environ.get("BOXES_DEPLOY_FINGERPRINT", ""),
    )
    application = boxserver.serve
