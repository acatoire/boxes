# Copyright (C) 2016-2017 Florian Festi
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
from __future__ import annotations

import argparse
import inspect
import json
from pathlib import Path
from typing import Any

import markdown
from markupsafe import Markup

from boxes.Color import Color
from boxes.generators import ui_groups_by_name, ui_groups
from boxes.generators.miniature.galleries import GALLERY_FOLDER, built_galleries
from boxes.scripts.pages.header import TouchHeaderMixin


def option_label(text: str) -> str:
    """Display form of an option name: ``base_size`` -> ``Base size``.

    Applied after gettext, so untranslated keys and translations alike start
    with a capital and show no underscore.
    """
    text = text.replace("_", " ").strip()
    return text[:1].upper() + text[1:]


class GeneratorUIMixin(TouchHeaderMixin):
    """Mixin that renders the touch-mode generator configuration page (/GeneratorName)."""

    @staticmethod
    def _arg_row(a: argparse.Action, prefix: str | None, defaults: dict | None, _: Any) -> dict[str, Any]:
        """Data of one form row (label, input, help) for ``generator.html``."""
        name = a.option_strings[0].replace("-", "")
        viewname = name
        if prefix and name.startswith(prefix + "_"):
            viewname = name[len(prefix) + 1:]
        display_name = getattr(a, "display_name", None)
        if display_name is not None:
            viewname = display_name

        default = (defaults or {}).get(name, None)
        value = default or a.default
        input_: dict[str, Any]
        if isinstance(a, argparse._StoreAction) and hasattr(a.type, "html"):
            # Argument types of boxes/args.py render their own widget.
            input_ = {"kind": "custom", "html": Markup(a.type.html(name, value, _))}  # type: ignore[union-attr]
        elif a.type == str and "\n" in a.default:
            lines = value.split("\n")
            input_ = {"kind": "textarea", "value": value,
                      "cols": max(len(line) for line in lines) + 10, "rows": len(lines) + 1}
        elif a.choices:
            # ``choice_labels`` ({choice: text}) lets a generator show more
            # than the bare value in the drop-down.
            labels: dict[str, str] = getattr(a, "choice_labels", {})
            # ``choice_info`` ({choice: {...}}) gives the page more about a
            # choice (e.g. an artist's profile), as JSON in ``data-info``.
            infos: dict[str, dict[str, Any]] = getattr(a, "choice_info", {})
            input_ = {"kind": "select", "options": [
                (e, _(labels.get(e, e)), e == value or str(e) == str(value),
                 GeneratorUIMixin._choice_info(infos.get(e), _))
                for e in a.choices
            ]}
        else:
            input_ = {"kind": "text", "value": value}
        return {
            "name": name,
            # gettext maps msgid "" to the .po header: never translate an empty label.
            "label": option_label(_(viewname)) if viewname else "",
            "help_html": Markup(markdown.markdown(_(a.help))) if a.help else "",
            "input": input_,
        }

    # Text fields of a ``choice_info`` entry that are translated.
    TRANSLATED_INFO_FIELDS = ("bio", "license")

    @staticmethod
    def _choice_info(info: dict[str, Any] | None, _: Any) -> str:
        """``data-info`` JSON of one choice, its texts translated ("" without info)."""
        if not info:
            return ""
        translated = {key: _(val) if key in GeneratorUIMixin.TRANSLATED_INFO_FIELDS and val else val
                      for key, val in info.items()}
        return json.dumps(translated, ensure_ascii=False, sort_keys=True)

    def _form_sections(self, box: Any, defaults: dict | None, _: Any) -> list[dict[str, Any]]:
        """Group the generator's argparse groups for ``generator.html``.

        Consecutive groups tagged by ``settingsGroup()`` (same ``super_group``)
        share one section under an umbrella toggle; other groups get a section
        without one. Settings groups (``prefix`` set) start collapsed, unless
        the group says otherwise with a ``collapsed`` attribute.
        """
        sections: list[dict[str, Any]] = []
        groupid = 0
        supergroupid = 0
        for group in box.argparser._action_groups[3:] + box.argparser._action_groups[:3]:
            actions = [a for a in group._group_actions
                       if not isinstance(a, argparse._HelpAction) and a.help != argparse.SUPPRESS]
            if not actions:
                continue
            super_group = getattr(group, "super_group", None)
            if not sections or super_group != sections[-1]["super_title"]:
                super_ = None
                if super_group is not None:
                    super_ = {"id": f"sg{supergroupid}", "title": super_group}
                    supergroupid += 1
                sections.append({"super_title": super_group, "super": super_, "groups": []})
            prefix = getattr(group, "prefix", None)
            sections[-1]["groups"].append({
                # "g" prefix: numeric ids would collide with the category ids
                # applyHiddenCategoriesMenu() reads from localStorage.
                "id": f"g{groupid}",
                "title": group.title,
                "nested": super_group is not None,
                # A generator may open or close a group of its own (``group.collapsed``).
                "collapsed": getattr(group, "collapsed", prefix is not None),
                "rows": [
                    self._arg_row(a, prefix, defaults, _)
                    for a in actions
                    if a.dest not in ("input", "output", "language")
                ],
            })
            groupid += 1
        return sections

    @staticmethod
    def _presets(box: object) -> list[dict[str, Any]]:
        """JSON parameter presets stored next to the generator source."""
        presets: list[dict[str, Any]] = []
        try:
            gen_file = Path(inspect.getfile(type(box)))
        except (TypeError, OSError):
            return presets
        for jf in sorted(gen_file.parent.glob("*.json")):
            try:
                presets.append({"name": jf.stem, "data": json.loads(jf.read_text(encoding="utf-8"))})
            except (ValueError, OSError):
                pass
        return presets

    @staticmethod
    def _breadcrumb(box: object) -> dict[str, Any] | None:
        """Category of the generator, for the «Category › Generator» breadcrumb."""
        ui_group_name: str = getattr(box, "ui_group", "")
        group = ui_groups_by_name.get(ui_group_name)
        title: str = group.title if group else ui_group_name
        if not title:
            return None
        group_id = next((i for i, g in enumerate(ui_groups) if g.name == ui_group_name), 0)
        return {"group_id": group_id, "title": title}

    def _artist_galleries(self, box: Any) -> str:
        """JSON ``{artist: [url, ...]}`` of the patchworks rendered at build time ("" without any).

        Only for a generator with an artist step; see ``boxes/generators/miniature/galleries.py``.
        """
        if not any(a.dest == "Artist_gallery" for a in box.argparser._actions):
            return ""
        galleries = {slug: [f"{self.static_url}/{GALLERY_FOLDER}/{name}" for name in names]
                     for slug, names in built_galleries(Path(self.staticdir)).items()}
        return json.dumps(galleries, sort_keys=True) if galleries else ""

    def genTouchArgs(
        self,
        name: str,
        box: Any,
        lang: object,
        action: str = "",
        defaults: dict | None = None,
        back_url: str = "",
    ) -> list[bytes]:
        """Touch-mode generator configuration page."""
        _ = lang.gettext  # type: ignore[attr-defined]
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""
        description_html = ""
        if box.description:
            description_html = Markup(
                markdown.markdown(_(box.description), extensions=["extra"])
                .replace('src="static/', f'src="{self.static_url}/')
            )
        header = self._touch_header_html(
            lang,
            back_url=back_url or f"TouchHub{langparam}",
            back_icon_only=True,
            center_html=self.render_fragment("_generator_tabs.html", lang),
        )
        return self.render_template(
            "generator.html",
            lang,
            page_css="generator",
            body_class="touch-args",
            header=header,
            name=name,
            doc=inspect.cleandoc(box.__doc__ or ""),  # same text on every Python version
            description_html=description_html,
            image_url=f"{self.static_url}/samples/{box.__class__.__name__}.jpg",
            no_img_msg=_(
                "There is no image yet. Please donate an image of your project on "
                '<a href=&quot;https://github.com/florianfesti/boxes/issues/628&quot; '
                'target=&quot;_blank&quot; rel=&quot;noopener&quot;>GitHub</a>!'
            ),
            breadcrumb=self._breadcrumb(box),
            action=action,
            sections=self._form_sections(box, defaults, _),
            presets=self._presets(box),
            artist_galleries=self._artist_galleries(box),
            # Default role colors for the preview's "show fill" toggle; the color
            # settings saved in localStorage take precedence.
            default_role_colors={role: Color.to_hex(getattr(Color, role)) for role in Color.ROLE_LABELS},
        )
