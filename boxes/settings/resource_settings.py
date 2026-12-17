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

"""ResourceSettings – reusable argparse group for picking one file out of a
folder of interchangeable assets (e.g. pre-drawn svg artwork).

One generator can load several independent resource pickers by registering
this settings group multiple times with a different prefix/folder each time::

    from boxes.settings.resource_settings import ResourceSettings, resource_path

    class MyGenerator(Boxes):
        def __init__(self) -> None:
            Boxes.__init__(self)
            self.addSettingsArgs(ResourceSettings, prefix="Character",
                                  folder=CHARACTER_DIR, label="Character")
            self.addSettingsArgs(ResourceSettings, prefix="Pet",
                                  folder=PET_DIR, label="Pet", optional=True)
            self.addSettingsArgs(ResourceSettings, prefix="Base",
                                  folder=BASE_DIR, label="Base", height=40.0)

        def render(self) -> None:
            path = resource_path(PET_DIR, self.Pet_resource)
            if path is not None:
                piece = load_svg_piece(path)
                ...
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
from collections.abc import Mapping
from typing import cast

from boxes import FloatStepper
from boxes.edges import Settings

# Sentinel choice used by optional resource pickers to mean "none selected".
NONE_CHOICE = "none"

# Sentinel meaning "the 'default' kwarg was not passed at all" -- distinct
# from a caller explicitly passing default=None (which means "start on the
# 'none' choice").
_DEFAULT_UNSET = object()


def discover_resources(folder, extensions: tuple[str, ...] = (".svg",)) -> list[str]:
    """Return the sorted stems of every matching file directly inside *folder*."""
    folder = pathlib.Path(folder)
    if not folder.is_dir():
        return []
    exts = {e.lower() for e in extensions}
    return sorted(p.stem for p in folder.iterdir() if p.is_file() and p.suffix.lower() in exts)


def resource_path(folder, name: str, extensions: tuple[str, ...] = (".svg",)) -> pathlib.Path | None:
    """Return the full path for a resource selected by stem *name*, or None."""
    if not name or name == NONE_CHOICE:
        return None
    folder = pathlib.Path(folder)
    exts = {e.lower() for e in extensions}
    for p in folder.iterdir():
        if p.is_file() and p.stem == name and p.suffix.lower() in exts:
            return p
    return None


# Dictionary of display names, next to the resources: {"<file stem>": "<English name>"}.
# The English name is also the msgid of its translations (see scripts/boxes2pot).
# ``python scripts/resource_names.py`` writes the entries of new files.
NAMES_FILE = "names.json"


def default_resource_name(stem: str) -> str:
    """Name guessed from a file stem: "gobelin-queen" -> "Gobelin Queen"."""
    return stem.replace("-", " ").replace("_", " ").title()


def resource_names(folder, extensions: tuple[str, ...] = (".svg",)) -> dict[str, str]:
    """English display name of every resource of *folder*, by file stem.

    Names come from the ``names.json`` dictionary of the folder; a resource
    missing from it gets a name guessed from its file name.
    """
    names: dict[str, str] = {}
    try:
        loaded = json.loads((pathlib.Path(folder) / NAMES_FILE).read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            names = {str(k): str(v) for k, v in loaded.items() if v}
    except (OSError, ValueError):
        pass
    return {stem: names.get(stem) or default_resource_name(stem) for stem in discover_resources(folder, extensions)}


def resource_name(folder, stem: str) -> str:
    """English display name of the resource *stem* of *folder*."""
    return resource_names(folder).get(stem) or default_resource_name(stem)


def namespaced_resources(folders: Mapping[str, pathlib.Path],
                         extensions: tuple[str, ...] = (".svg",)) -> list[str]:
    """``"<namespace>/<stem>"`` of every resource of *folders* ({namespace: folder})."""
    return [f"{ns}/{stem}" for ns, folder in folders.items() for stem in discover_resources(folder, extensions)]


def namespaced_names(folders: Mapping[str, pathlib.Path],
                     extensions: tuple[str, ...] = (".svg",)) -> dict[str, str]:
    """English display name of every ``"<namespace>/<stem>"`` resource of *folders*."""
    return {f"{ns}/{stem}": name
            for ns, folder in folders.items()
            for stem, name in resource_names(folder, extensions).items()}


def split_namespaced(folders: Mapping[str, pathlib.Path], value: str,
                     extensions: tuple[str, ...] = (".svg",)) -> tuple[pathlib.Path, str] | None:
    """``(folder, stem)`` of the resource ``"<namespace>/<stem>"``, or None.

    The stem is only compared with the files found in the folder, never
    joined to a path, so a value cannot point outside the folders.
    """
    namespace, sep, stem = value.partition("/")
    folder = folders.get(namespace) if sep else None
    if folder is None or stem not in discover_resources(folder, extensions):
        return None
    return folder, stem


class NamespacedChoice:
    """argparse type of a namespaced resource: a bare stem (an older link or
    file) becomes ``"<namespace>/<stem>"`` of the first namespace holding it."""

    def __init__(self, folders: Mapping[str, pathlib.Path], extensions: tuple[str, ...] = (".svg",)) -> None:
        self.folders = dict(folders)
        self.extensions = extensions

    def __call__(self, value: str) -> str:
        if "/" in value or value == NONE_CHOICE:
            return value
        for namespace, folder in self.folders.items():
            if value in discover_resources(folder, self.extensions):
                return f"{namespace}/{value}"
        return value


class ResourceSettings(Settings):
    """Resource Settings

    Lets the user pick one file (by name) from a folder of interchangeable
    assets. Registering this group multiple times with different prefixes is
    the common way to offer several independent resource choices in one
    generator.

     * resource : "" : selected file name (stem), "none" when optional and unset.
       Its starting value is controlled by the ``default=`` kwarg -- see
       ``parserArguments`` below.
     * height : only present when registered with a ``height=<default mm>``
       kwarg (its value becomes this argument's default). Target height in
       mm; 0 means "use the artwork's native size". Any other value scales
       the resource proportionally, which also changes e.g. a round piece's
       diameter.
    """

    absolute_params: dict = {"resource": ""}
    relative_params: dict = {}

    @classmethod
    def parserArguments(
        cls,
        parser: argparse.ArgumentParser,
        prefix: str | None = None,
        **defaults: object,
    ) -> None:
        """Register a dynamic ``choices`` argument populated from *folder*.

        Required keyword: ``folder`` (path to the resource directory), or
        ``folders`` (``{namespace: directory}``: the choices are then
        ``"<namespace>/<stem>"`` and a bare stem is still accepted, see
        :class:`NamespacedChoice`).
        Optional keywords: ``label`` (group title, defaults to *prefix*),
        ``extensions`` (defaults to ``(".svg",)``), ``optional`` (adds a
        "none" choice, defaults to ``False``), ``height`` (a default mm
        value that both enables and seeds a target-height argument used to
        scale the resource; omit it to not offer height scaling at all),
        ``height_presets`` (an optional list of common mm values rendered as
        one-click buttons next to the height stepper -- ignored unless
        ``height`` is also set) and ``default`` (the starting selection --
        omit it to just default to the first
        discovered resource, or pass ``None`` to start on "none" (requires
        ``optional=True``), ``"random"`` to pick a random resource each time
        this generator's argument parser is built, or any other string to
        search the discovered resource names for a case-insensitive
        substring match, falling back to the first resource if none match)
        and ``random_exclude`` (name prefixes a ``"random"`` default never
        picks, e.g. ``("test-",)``; those resources stay selectable).
        """
        folder = defaults.pop("folder", None)
        folders = cast(Mapping[str, pathlib.Path] | None, defaults.pop("folders", None))
        if folder is None and folders is None:
            raise ValueError("ResourceSettings requires a 'folder' kwarg pointing to the resource directory")
        extensions = cast(tuple[str, ...], defaults.pop("extensions", (".svg",)))
        optional = bool(defaults.pop("optional", False))
        height_default = defaults.pop("height", None)
        height_presets = cast(list[float] | None, defaults.pop("height_presets", None))
        requested_default = defaults.pop("default", _DEFAULT_UNSET)
        random_exclude = cast(tuple[str, ...], defaults.pop("random_exclude", ()))
        label = str(defaults.pop("label", prefix or "Resource"))

        prefix = prefix or "Resource"
        group = parser.add_argument_group(f"{label} Settings")
        group.prefix = prefix  # type: ignore[attr-defined]

        if folders is not None:
            choices = namespaced_resources(folders, extensions)
            labels = namespaced_names(folders, extensions)
            value_type: object = NamespacedChoice(folders, extensions)
        else:
            choices = discover_resources(folder, extensions)
            labels = resource_names(folder, extensions)
            value_type = str
        if optional:
            choices = [NONE_CHOICE] + choices
        if not choices:
            choices = [NONE_CHOICE]

        if requested_default is _DEFAULT_UNSET:
            default = str(defaults.get("resource", ""))
            if default not in choices:
                default = choices[0]
        elif requested_default is None:
            default = NONE_CHOICE if NONE_CHOICE in choices else choices[0]
        elif requested_default == "random":
            pool = [c for c in choices if c != NONE_CHOICE and not c.startswith(random_exclude)] or choices
            default = random.choice(pool)
        else:
            search = str(requested_default).lower()
            matches = [c for c in choices if search in c.lower()]
            default = matches[0] if matches else choices[0]

        resource_action = group.add_argument(
            f"--{prefix}_resource",
            action="store", type=value_type,  # type: ignore[arg-type]
            default=default,
            choices=choices,
            help=f"{label} to use")
        # The group heading ("{label} Settings") already names this control,
        # so its own row label would just repeat "resource" -- blank it out.
        resource_action.display_name = ""  # type: ignore[attr-defined]
        # Drop-downs show the name of the dictionary instead of the file name.
        resource_action.choice_labels = labels  # type: ignore[attr-defined]
        # A default drawn at random differs on every visit: a link must always name the choice.
        resource_action.random_default = requested_default == "random"  # type: ignore[attr-defined]

        if height_default is not None:
            group.add_argument(
                f"--{prefix}_height",
                action="store", type=FloatStepper(0.5, presets=height_presets),
                default=float(cast(float, height_default)),
                help=f"{label} height in mm (0 = use the artwork's native size; "
                     f"scales it proportionally, e.g. also changes a round piece's diameter)")

    def __init__(self, thickness: float, relative: bool = True, **kw: object) -> None:
        # No relative params; thickness stored for API compatibility only.
        self.values: dict = {}
        self.thickness = thickness
