# Copyright (C) 2026 boxes-acatoire contributors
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

"""/miniaturelines: add the ground and scale lines to a miniature svg file.

The file never leaves the browser: ``static/miniaturelines.js`` shows it,
lets the user drag the lines into place and offers the result as a download.
This module only hands it the exact colors of :class:`boxes.Color.Color`.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import parse_qs

from boxes.Color import Color
from boxes.generators.miniature import EYE_HEIGHT, SCALES, kind_folders, resolve_resource
from boxes.generators.miniature.library import discover_artists
from boxes.i18n import N_
from boxes.settings.resource_settings import discover_resources, resource_names, resource_path
from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin


# Typical height [m] of the usual subjects, from the ground to the top of the
# head (to the shoulder for four-legged creatures), grouped for the guide on
# the side of the page. Indicative values: fantasy species in the range the
# Dungeons & Dragons rules give, Star Wars heights as published for the
# films, Warhammer and dragon sizes as commonly quoted (no official figure).
SPECIES_HEIGHTS: tuple[tuple[str, tuple[tuple[str, float], ...]], ...] = (
    (N_("Fantasy species"), (
        (N_("Kobold"), 0.75),
        (N_("Halfling"), 0.9),
        (N_("Goblin"), 1.0),
        (N_("Gnome"), 1.05),
        (N_("Dwarf"), 1.35),
        (N_("Elf"), 1.7),
        (N_("Human"), 1.75),
        (N_("Tiefling"), 1.75),
        (N_("Orc"), 1.9),
        (N_("Dragonborn"), 2.0),
    )),
    (N_("Monsters and animals"), (
        (N_("Rat"), 0.1),
        (N_("Cat (to the shoulder)"), 0.25),
        (N_("Large dog (to the shoulder)"), 0.75),
        (N_("Wolf (to the shoulder)"), 0.8),
        (N_("Horse (to the shoulder)"), 1.6),
        (N_("Owlbear"), 2.5),
        (N_("Troll"), 2.7),
        (N_("Ogre"), 2.9),
        (N_("Young dragon (to the shoulder)"), 3.0),
        (N_("Hill giant"), 4.9),
        (N_("Adult dragon (to the shoulder)"), 5.0),
    )),
    (N_("Science fiction"), (
        (N_("Yoda"), 0.66),
        (N_("R2-D2"), 1.09),
        (N_("Stormtrooper"), 1.83),
        (N_("B1 battle droid"), 1.93),
        (N_("Darth Vader"), 2.03),
        (N_("Space Marine"), 2.1),
        (N_("Chewbacca"), 2.28),
        (N_("Terminator (Warhammer)"), 2.5),
        (N_("Dreadnought (Warhammer)"), 4.0),
    )),
)


# Artwork of the Miniature Workshop the page can open directly: kind -> group title.
ARTWORK_KINDS: dict[str, str] = {
    "character": N_("Characters"),
    "pet": N_("Pets"),
}


def artwork_path(reference: str) -> Path | None:
    """File of the artwork ``<kind>/<artist>/<name>`` (or ``<kind>/<name>``), or None.

    The name is only ever compared with the files found in the folders, never
    joined to a path, so a reference cannot point outside them.
    """
    kind, _, drawing = reference.partition("/")
    if kind not in ARTWORK_KINDS:
        return None
    found = resolve_resource(kind, drawing)
    return resource_path(*found) if found else None


def artwork_groups() -> list[tuple[str, list[dict[str, object]]]]:
    """Artwork to offer, per group: reference, kind, display name, artist (slug and name) and
    whether it already has its lines."""
    artist_names = {a.slug: a.name for a in discover_artists()}
    groups: list[tuple[str, list[dict[str, object]]]] = []
    for kind, title in ARTWORK_KINDS.items():
        entries: list[dict[str, object]] = []
        for artist, folder in kind_folders(kind).items():
            names = resource_names(folder)
            for name in discover_resources(folder):
                path = resource_path(folder, name)
                text = path.read_text(encoding="utf-8", errors="replace").lower() if path else ""
                entries.append({"ref": f"{kind}/{artist}/{name}", "kind": kind, "label": names[name],
                                "artist_slug": artist, "artist": artist_names.get(artist, artist),
                                "done": Color.TECH_GROUND_HEX in text})
        groups.append((title, entries))
    return groups


def artwork_artists(groups: list[tuple[str, list[dict[str, object]]]]) -> list[tuple[str, str]]:
    """(slug, name) of every artist with artwork in *groups*, sorted by name."""
    found = {str(e["artist_slug"]): str(e["artist"]) for _, entries in groups for e in entries}
    return sorted(found.items(), key=lambda item: item[1].lower())


def technical_lines() -> dict[str, object]:
    """Colors and lengths of the technical lines, for the page script."""
    return {
        "ground": Color.TECH_GROUND_HEX,
        # real length [m] -> color, shortest first
        "scales": [{"length": length, "color": color}
                   for color, length in sorted(Color.TECH_SCALE_LENGTHS.items(), key=lambda item: item[1])],
        # millimeters per meter at the default 28 mm scale, for the size hint
        "mmPerMeter": SCALES["28mm"][0] / EYE_HEIGHT,
    }


class MiniatureLinesUIMixin(TouchHeaderMixin):
    """Mixin that renders the /miniaturelines page."""

    def serveMiniatureLines(self, environ: object, start_response: object, lang: object) -> list[bytes]:
        """Render the /miniaturelines page (template ``miniaturelines.html``).

        ``?art=<kind>/<artist>/<name>`` returns that artwork file instead, for the page to open.
        """
        reference = parse_qs(environ.get("QUERY_STRING", "")).get("art", [""])[0]  # type: ignore[attr-defined]
        if reference:
            path = artwork_path(reference)
            if path is None:
                start_response("404 Not Found", [("Content-type", "text/plain; charset=utf-8")])  # type: ignore[operator]
                return [b"Unknown artwork"]
            start_response("200 OK", [("Content-type", "image/svg+xml"),  # type: ignore[operator]
                                      ("Cache-Control", "no-store")])
            return [path.read_bytes()]
        groups = artwork_groups()
        lang_name = lang.info().get("language", None) or ""  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""
        start_response("200 OK", list(HTML_HEADERS))  # type: ignore[operator]
        return self.render_template(
            "miniaturelines.html",
            lang,
            page_css="miniaturelines",
            header=self._touch_header_html(lang, back_url=f"TouchHub{langparam}", back_icon_only=True),
            technical=technical_lines(),
            species=SPECIES_HEIGHTS,
            artwork=groups,
            artwork_artists=artwork_artists(groups),
            generator_url=f"MiniatureWorkshop{langparam}",
        )
