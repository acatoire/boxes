# Copyright (C) 2016-2017 Florian Festi
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
from __future__ import annotations

from markupsafe import Markup

from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin


class CategoriesUIMixin(TouchHeaderMixin):
    """Mixin that renders the /categories (Selection) page in touch style."""

    def serveCategorySettings(self, environ: object, start_response: object, lang: object) -> list[bytes]:
        """Render the /categories (Selection) page (template ``categories.html``)."""
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""
        home_url = f"TouchHub{langparam}"

        categories = [
            {"id": nr, "count": len(group.generators), "title": group.title}
            for nr, group in enumerate(self.groups)
        ]

        label_counts: dict[str, int] = {}
        no_label_count = 0
        for group in self.groups:
            for gen in group.generators:
                tags: list[str] = getattr(gen, "tags", [])
                if not tags:
                    no_label_count += 1
                for tag in tags:
                    label_counts[tag] = label_counts.get(tag, 0) + 1
        labels = [{"tag": tag, "count": label_counts[tag]} for tag in sorted(label_counts)]

        start_response("200 OK", HTML_HEADERS)  # type: ignore[operator]
        return self.render_template(
            "categories.html",
            lang,
            page_css="categories",
            body_class="touch-cat",
            header=Markup(self._touch_header_html(lang, back_url=home_url, back_icon_only=True)),
            categories=categories,
            labels=labels,
            no_label_count=no_label_count,
            home_url=home_url,
        )
