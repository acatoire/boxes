# Copyright (C) 2013-2016 Florian Festi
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
"""Texts shown by the JavaScript of the web UI.

``base.html`` exposes them, translated, as ``window.BOXES_I18N``; the JS reads
them with ``bxT(msgid, {name: value})`` (see ``static/theme.js``). The msgid is the
English text itself, with ``{name}`` placeholders.
"""
from __future__ import annotations

from boxes.i18n import N_

JS_MSGIDS: tuple[str, ...] = (
    N_('No results for "{query}"'),
    N_("{count} part"),
    N_("{count} parts"),
    N_("Sheet:"),
    N_("Fits on 1 sheet"),
    N_("Needs ~{count} sheets (estimated from {parts} parts)"),
    N_("Needs {count} sheets ({grid} grid)"),
    N_("Turn off material calculation"),
    N_("Custom"),
    N_("No shop"),
    N_("Invalid JSON file."),
    N_("My batch ({count})"),
    N_("Remove"),
    N_("Empty the batch?"),
    N_("Generating {count} pieces…"),
    N_("Added to the batch ({count})"),
    N_("You have manually updated the Layout.  Do you wish to regenerate it?"),
    N_("Enter a name and a price (0 or more) in row {rows}."),
    N_("Put the default materials back in the list? Nothing is saved until you press Save."),
    N_("The file does not contain a valid list of materials."),
    N_("Could not save in this browser (storage not available)."),
    N_("This file is not a valid svg file."),
    N_("At the 28 mm scale this miniature will be {height} mm tall."),
    # Caption of the Miniature Workshop (also used by the generator itself).
    N_("{character} with {pets}"),
    N_("{first} and {second}"),
    # Artist step of the Miniature Workshop.
    N_("Artist"),
    N_("Choose the artist"),
    N_("Choose this artist"),
    N_("License: {license}"),
)
