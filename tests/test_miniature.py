"""MiniatureWorkshop: technical lines, game scale, generated base tab."""
from __future__ import annotations

import json
import random
import re
import shutil
from pathlib import Path

import pytest

import boxes.generators.miniature as miniature
from boxes.Color import Color
from boxes.generators.miniature import library, svgscan
from boxes.generators.miniature.svgimport import load_svg_piece
from boxes.settings.resource_settings import NAMES_FILE, discover_resources

EXAMPLES = Path(__file__).resolve().parent.parent / "documentation" / "src" / "miniature"
ERROR_STROKE = 'stroke="rgb(128,0,255)"'
GROUND_STROKE = 'stroke="rgb(255,128,0)"'

# file stem -> (real height [m], real length of its scale line [m])
SUBJECTS = {
    "example-giant-rat-10cm": (0.5, 0.1),
    "example-dwarf-50cm": (1.3, 0.5),
    "example-human-1m": (1.75, 1.0),
    "example-ogre-2m": (2.6, 2.0),
}


TEST_ARTIST = miniature.ARTISTS_DIR / "test"


@pytest.fixture
def example_characters(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Make the documentation examples the drawings of the only artist."""
    for kind in ("character", "pet"):
        shutil.copytree(EXAMPLES, tmp_path / "examples" / kind)
    shutil.copytree(miniature.BASE_DIR, tmp_path / "examples" / "base")
    monkeypatch.setattr(miniature, "ARTISTS_DIR", tmp_path)


def render(*args: str) -> tuple[miniature.MiniatureWorkshop, str]:
    random.seed(0)
    box = miniature.MiniatureWorkshop()
    box.parseArgs(["--Pet_resource=none", "--Pet2_resource=none", *args])
    box.metadata["reproducible"] = True
    box.open()
    box.render()
    return box, box.close().getvalue().decode()


@pytest.mark.parametrize("stem", SUBJECTS)
def test_examples_carry_valid_technical_lines(stem: str) -> None:
    path = EXAMPLES / f"{stem}.svg"
    real_height, line_length = SUBJECTS[stem]
    piece = load_svg_piece(path)

    assert svgscan.check_technical(path) == []
    assert piece.ground is not None and piece.scale_line is not None
    assert piece.scale_line[1] == line_length
    assert piece.drawn_mm_per_m == pytest.approx(piece.height / real_height, rel=1e-3)
    # The technical lines are not part of the artwork.
    assert {color for color, _ in piece.shapes} == {"#ff0000", "#0000ff"}


@pytest.mark.parametrize("stem", SUBJECTS)
@pytest.mark.parametrize("scale", ["28mm", "32mm"])
def test_artwork_is_resized_to_the_game_scale(example_characters: None, stem: str, scale: str) -> None:
    box, _ = render(f"--Character_resource={stem}", "--Base_resource=none", f"--Scale={scale}")
    item = box._load(EXAMPLES, stem)
    assert item is not None
    eye_height = miniature.SCALES[scale][0]
    assert item.height == pytest.approx(SUBJECTS[stem][0] * eye_height / miniature.EYE_HEIGHT, rel=1e-3)


def test_custom_scale(example_characters: None) -> None:
    box, _ = render("--Character_resource=example-human-1m", "--Scale=custom", "--Scale_custom=40")
    assert box.mm_per_meter() == pytest.approx(40 / 1.63)


def test_tab_follows_thickness_and_base(example_characters: None) -> None:
    box, _ = render("--Character_resource=example-ogre-2m", "--Base_size=40mm", "--thickness=5")
    item = box._load(EXAMPLES, "example-ogre-2m")
    assert item is not None
    assert box._size_tab(item, 40.0, 0.6, 0.9)
    assert item.tab == pytest.approx(10.0)  # the standard of the 28 mm scale
    assert item.lift == pytest.approx(5.0)  # the ground line is the bottom of the artwork


def test_base_too_small_is_drawn_in_error_color(example_characters: None) -> None:
    _, fits = render("--Character_resource=example-ogre-2m", "--Base_size=40mm", "--Base_auto_size=0")
    _, too_small = render("--Character_resource=example-ogre-2m", "--Base_size=25mm", "--Base_auto_size=0")
    assert ERROR_STROKE not in fits
    assert ERROR_STROKE in too_small


def test_technical_lines_are_hidden_unless_asked(example_characters: None) -> None:
    _, hidden = render("--Character_resource=example-human-1m")
    _, shown = render("--Character_resource=example-human-1m", "--Show_technical_lines=1")
    assert GROUND_STROKE not in hidden
    assert GROUND_STROKE in shown


def test_artwork_without_lines_keeps_its_size(tmp_path: Path) -> None:
    (tmp_path / "plain.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="20mm" height="30mm" viewBox="0 0 20 30">'
        '<path d="M2,2 L18,2 L18,28 L2,28 Z" fill="none" stroke="#ff0000"/></svg>')
    box, _ = render("--Scale=75mm")
    item = box._load(tmp_path, "plain")
    assert item is not None
    assert item.scale == 1.0 and item.tab == 0.0


def test_scan_flags_a_near_miss_orange(tmp_path: Path) -> None:
    text = (EXAMPLES / "example-human-1m.svg").read_text().replace("#ff8000", "#fe8101")
    (tmp_path / "off.svg").write_text(text)
    report = svgscan.scan_folder(tmp_path)
    assert "close to `#ff8000` but not exact" in report
    assert "no ground line" in report
    assert svgscan.is_technical("#fe8101")
    assert not svgscan.is_technical(Color.to_hex(Color.OUTER_CUT))


@pytest.mark.parametrize("dest", ["Scale", "Base_size"])
def test_drop_down_choices_have_labels(dest: str) -> None:
    box = miniature.MiniatureWorkshop()
    action = next(a for a in box.argparser._actions if a.dest == dest)
    assert set(action.choice_labels) == set(action.choices)  # type: ignore[attr-defined]


def test_base_size_sets_the_base_diameter() -> None:
    preset, _ = render("--Base_resource=wood", "--Base_size=60mm", "--Base_size_custom=33")
    custom, _ = render("--Base_resource=wood", "--Base_size=custom", "--Base_size_custom=33")
    assert preset.base_height() == 60.0
    assert custom.base_height() == 33.0
    base = preset._load(miniature.BASE_DIR, "wood", preset.base_height())
    assert base is not None and base.height == pytest.approx(60.0)


def test_square_base_replaces_the_round_outline() -> None:
    # Without the fill outline: its lines stop along the cut, which differs between the two.
    args = ("--Character_resource=test-dwarf", "--Base_resource=wood", "--Base_size=40mm",
            "--FillOutline_enabled=0")
    _, round_svg = render(*args)
    _, square_svg = render(*args, "--Base_shape=square")
    rectangle = re.compile(r'd="M [\d.]+ [\d.]+ H [\d.]+ V [\d.]+ H [\d.]+ V [\d.]+ Z"')
    # One more rectangle (the square outline), the same number of paths (the round outline is gone).
    assert len(rectangle.findall(square_svg)) == len(rectangle.findall(round_svg)) + 1
    assert square_svg.count("<path") == round_svg.count("<path")


@pytest.mark.parametrize("folder, stem, real_height", [
    (TEST_ARTIST / "character", "test-human", 1.75),
    (TEST_ARTIST / "character", "test-dwarf", 1.3),
    (TEST_ARTIST / "pet", "test-pet", 20.0 / 19.337 * 0.5),  # 20 mm drawn, 50 cm line of 19.337 mm
])
def test_wireframe_test_pieces(folder: Path, stem: str, real_height: float) -> None:
    """The selectable wireframe pieces come out at their real size for the scale."""
    assert svgscan.check_technical(folder / f"{stem}.svg") == []
    box, _ = render("--Character_resource=test-human", "--Pet_resource=test-pet")
    item = box._load(folder, stem)
    assert item is not None
    assert item.height == pytest.approx(real_height * 28 / miniature.EYE_HEIGHT, rel=1e-3)


def test_random_default_comes_from_the_first_artist() -> None:
    for seed in range(200):
        random.seed(seed)
        box = miniature.MiniatureWorkshop()
        defaults = {a.dest: a.default for a in box.argparser._actions}
        assert defaults["Artist"] == "lofi-layers"
        for dest in ("Character_resource", "Pet_resource", "Base_resource"):
            assert defaults[dest].startswith("lofi-layers/")
    assert "test/test-human" in next(a for a in box.argparser._actions if a.dest == "Character_resource").choices


def test_artists_and_their_profiles() -> None:
    artists = library.discover_artists()
    assert [a.slug for a in artists] == ["lofi-layers", "test"]  # test artists last
    lofi = artists[0]
    assert lofi.name == "LoFi Layers" and not lofi.test and artists[1].test
    assert lofi.bio and lofi.license
    assert all(url.startswith("https://") for url in lofi.links.values())
    assert set(library.kind_folders("base")) == {"lofi-layers", "test"}


def test_a_bare_drawing_name_still_works() -> None:
    """Links and saved files from before the artists name the drawing only."""
    box, _ = render("--Character_resource=dwarf-cleric", "--Pet_resource=test-pet", "--Base_resource=wood")
    assert box.Character_resource == "lofi-layers/dwarf-cleric"
    assert box.Pet_resource == "test/test-pet"
    assert box._default_label() == "Dwarf Cleric\nwith Test Pet"


def test_drawing_names_stay_inside_the_artists_folders() -> None:
    assert miniature.resolve_resource("character", "lofi-layers/dragon") is not None
    for value in ("lofi-layers/../test/test-human", "nobody/dragon", "lofi-layers/", "../../pyproject"):
        assert miniature.resolve_resource("character", value) is None


def test_gallery_shows_only_the_artist_drawings() -> None:
    box, svg = render("--Artist=test", "--Artist_gallery=1", "--Font_font_as_path=0")
    _, miniature_svg = render("--Character_resource=test/test-human", "--Artist_gallery=0",
                              "--Font_font_as_path=0")
    assert box.Artist == "test"
    # The test drawings only: no board with its caption, date and scale bar.
    assert "<text" not in svg and "<text" in miniature_svg


def test_artwork_under_the_ground_line_is_cut_off(tmp_path: Path) -> None:
    """A file as the /miniaturelines page writes it: an old drawn tab under the ground line goes."""
    source = miniature.CHARACTER_DIR / "dwarf-cleric.svg"
    lines = ('<path d="M44.461,109.913 L72.597,109.913" fill="none" stroke="#ff8000" data-boxes-technical="ground"/>'
             '<path d="M83.446,109.913 L83.446,84.829" fill="none" stroke="#ff9e00" data-boxes-technical="scale"'
             ' data-real-height="1.75" data-real-length="1" data-feet="105"/>'
             '<text x="84.4" y="97" fill="#ff9e00" font-size="1.5" data-boxes-technical="label">1 m</text>')
    # The artwork as it was drawn, before it got its own lines.
    drawing = re.sub(r'<(path|text)\b[^>]*data-boxes-technical[^>]*(/>|>[^<]*</\1>)', "", source.read_text())
    assert "data-boxes-technical" not in drawing
    unmarked, marked = tmp_path / "dwarf.svg", tmp_path / "dwarf-marked.svg"
    unmarked.write_text(drawing)
    marked.write_text(drawing.replace("</svg>", lines + "</svg>"))

    original, piece = load_svg_piece(unmarked), load_svg_piece(marked)
    assert svgscan.check_technical(marked) == []
    assert piece.height < original.height - 2.0  # the tab is gone
    assert piece.ground is not None and piece.ground[2] == pytest.approx(0.0, abs=1e-6)
    assert piece.ground[1] - piece.ground[0] > 10.0  # spans the feet actually standing on the line
    for _, ops in piece.shapes:
        assert min(op[-1] for op in ops) >= -1e-6
    assert piece.scale_line == (pytest.approx(25.084), 1.0)


def test_page_gets_the_colors_of_the_color_module() -> None:
    from boxes.scripts.pages.miniature_lines import technical_lines

    technical = technical_lines()
    assert technical["ground"] == Color.TECH_GROUND_HEX
    assert [(s["length"], s["color"]) for s in technical["scales"]] == [  # type: ignore[union-attr, index]
        (0.1, "#ff8a00"), (0.5, "#ff9400"), (1.0, "#ff9e00"), (2.0, "#ffa800")]


@pytest.mark.parametrize("folder", [miniature.CHARACTER_DIR, miniature.PET_DIR, miniature.BASE_DIR])
def test_every_artwork_has_a_name_in_its_dictionary(folder: Path) -> None:
    """``python scripts/resource_names.py`` keeps names.json in step with the files."""
    names = json.loads((Path(folder) / NAMES_FILE).read_text(encoding="utf-8"))
    assert set(names) == set(discover_resources(folder))
    assert all(names.values())


def test_drop_downs_show_the_names_of_the_dictionary() -> None:
    box = miniature.MiniatureWorkshop()
    action = next(a for a in box.argparser._actions if a.dest == "Character_resource")
    assert action.choice_labels["lofi-layers/forset-druid"] == "Forest Druid"  # type: ignore[attr-defined]
    assert set(action.choice_labels) == set(action.choices or [])  # type: ignore[attr-defined]


def test_caption_uses_translated_names() -> None:
    french = {"Dwarf Cleric": "Clerc nain", "Rat": "Rat", "Crow": "Corbeau",
              miniature.CAPTION_WITH: "{character} avec {pets}", miniature.CAPTION_AND: "{first} et {second}"}
    assert miniature._compose_label("dwarf-cleric", "rat", "crow") == "Dwarf Cleric\nwith Rat and Crow"
    assert miniature._compose_label("dwarf-cleric", "rat", "crow", lambda s: french.get(s, s)) == "Clerc nain\navec Rat et Corbeau"
    assert miniature._compose_label("dwarf-cleric", "none", None) == "Dwarf Cleric"
    assert miniature._compose_label(None, "rat", "none") == "Rat"


@pytest.mark.parametrize("scale, character, large, pet", [
    ("15mm", 5.0, 10.0, 2.5), ("25mm", 9.0, 18.0, 4.5), ("28mm", 10.0, 20.0, 5.0),
    ("32mm", 11.0, 22.0, 5.5), ("54mm", 19.0, 38.0, 9.5), ("75mm", 26.0, 52.0, 13.0),
])
def test_tab_has_a_standard_width_per_scale(scale: str, character: float, large: float, pet: float) -> None:
    box, _ = render(f"--Scale={scale}")
    assert box.standard_tab(40.0) == box.standard_tab(25.0) == box.standard_tab(None) == character
    assert box.standard_tab(50.0) == large
    assert box.standard_tab(40.0, pet=True) == box.standard_tab(100.0, pet=True) == pet


def test_miniatures_of_one_scale_share_their_tab(example_characters: None) -> None:
    """Different characters on different bases get the same tab and the same slot."""
    tabs = set()
    for stem, base in (("example-human-1m", "25mm"), ("example-dwarf-50cm", "32mm"), ("example-human-1m", "40mm")):
        box, _ = render(f"--Character_resource={stem}", f"--Base_size={base}")
        item = box._load(EXAMPLES, stem)
        assert item is not None
        assert box._size_tab(item, box.base_height(), 0.6, 0.9)
        tabs.add(item.tab)
    assert tabs == {10.0}


def test_stubs_of_an_old_tab_are_dropped(tmp_path: Path) -> None:
    """A ground line a hair under the top of a drawn tab leaves no stray marks."""
    (tmp_path / "stub.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="30mm" height="40mm" viewBox="0 0 30 40">'
        '<path d="M10,30 L2,30 L2,2 L28,2 L28,30 L20,30" fill="none" stroke="#ff0000"/>'    # outline, open at the tab
        '<path d="M10,30 L10,35 L20,35 L20,30" fill="none" stroke="#ff0000"/>'             # old drawn tab
        '<path d="M10,30.1 L20,30.1" fill="none" stroke="#ff8000"/>'
        '<path d="M29,30.1 L29,10.1" fill="none" stroke="#ff9e00"/></svg>')
    piece = load_svg_piece(tmp_path / "stub.svg")
    assert len(piece.shapes) == 1  # only the outline: the 0.1 mm stubs of the tab are gone
    assert piece.ground is not None and piece.ground[:2] == pytest.approx((8.0, 18.0))


def test_outline_ending_a_hair_above_the_ground_line_is_joined(tmp_path: Path) -> None:
    """The outline stops 0.15 mm above the ground line: its ends still carry the tab."""
    (tmp_path / "hair.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="30mm" height="40mm" viewBox="0 0 30 40">'
        '<path d="M8,30 L2,28 L2,2 L28,2 L28,28 L22,30" fill="none" stroke="#ff0000"/>'
        '<path d="M12,30.15 L18,30.15" fill="none" stroke="#ff8000"/>'      # drawn shorter than the opening
        '<path d="M29,30.15 L29,10.15" fill="none" stroke="#ff9e00"/></svg>')
    piece = load_svg_piece(tmp_path / "hair.svg")
    assert piece.ground is not None
    assert piece.ground[1] - piece.ground[0] == pytest.approx(14.0)  # the opening, not the drawn line
    (_, ops), = piece.shapes
    assert ops[0][2] == pytest.approx(piece.ground[2]) and ops[-1][2] == pytest.approx(piece.ground[2])


def test_parsed_artwork_is_cached_until_the_file_changes(tmp_path: Path) -> None:
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="20mm" height="{h}mm" viewBox="0 0 20 {h}">'
           '<path d="M2,2 L18,2 L18,{y} L2,{y} Z" fill="none" stroke="#ff0000"/></svg>')
    path = tmp_path / "cached.svg"
    path.write_text(svg.format(h=30, y=28))
    first = load_svg_piece(path)
    assert load_svg_piece(path) is first
    path.write_text(svg.format(h=40, y=38))
    assert load_svg_piece(path).height == pytest.approx(first.height + 10.0)


@pytest.mark.parametrize("stem, scale, size", [
    ("soldier-human", "32mm", 40.0),    # 41 mm tall: the standard size closest to its height
    ("treant", "32mm", 75.0),           # 75 mm tall
    ("soldier-human", "54mm", 75.0),    # same human, twice as tall
])
def test_automatic_base_size_follows_the_height(stem: str, scale: str, size: float) -> None:
    box, _ = render(f"--Scale={scale}")
    character = box._load(miniature.CHARACTER_DIR, stem)
    assert box.auto_base_size(character, []) == size


@pytest.mark.parametrize("stem, size", [
    ("dwarf-cleric", 25.0),         # Medium
    ("soldier-human", 25.0),
    ("ork-warlock", 25.0),          # 2.5 m with its hat: still Medium
    ("owlbear", 50.0),              # Large
    ("treant", 50.0),
])
def test_automatic_base_size_alone_at_the_dnd_scale_is_a_dnd_size(stem: str, size: float) -> None:
    """A character alone at 28 mm gets the D&D base of its size category, not the closest size."""
    box, _ = render("--Scale=28mm")
    character = box._load(miniature.CHARACTER_DIR, stem)
    assert box.auto_base_size(character, []) == size


def test_automatic_base_size_leaves_room_for_feet_and_slots() -> None:
    box, _ = render()
    dwarf = box._load(miniature.CHARACTER_DIR, "dwarf-cleric")
    rat, crow = (box._load(miniature.PET_DIR, stem) for stem in ("rat", "crow"))
    assert dwarf is not None and rat is not None and crow is not None
    alone = box.auto_base_size(dwarf, [])
    crowded = box.auto_base_size(dwarf, [rat, crow])  # the rat's feet would leave a 25 mm base
    assert crowded > alone
    assert crowded >= rat.footprint / miniature._PET_FOOT_SHARE > alone
    assert box._slots_fit(crowded, dwarf, [rat, crow])
    assert dwarf.footprint <= 0.9 * alone


def test_automatic_base_size_overrides_base_size() -> None:
    _, manual = render("--Character_resource=treant", "--Base_resource=wood", "--Base_size=25mm",
                       "--Base_auto_size=0")
    box, automatic = render("--Character_resource=treant", "--Base_resource=wood", "--Base_size=25mm",
                            "--Base_auto_size=1")
    assert manual != automatic
    assert ERROR_STROKE in manual and ERROR_STROKE not in automatic  # the treant's feet need a larger base


def test_board_is_as_wide_as_its_caption() -> None:
    """A narrow character alone, its caption wider than it: the border goes around the caption."""
    box, svg = render("--Character_resource=kobold-warrior", "--Pet_resource=none", "--Base_resource=none")
    caption = box._default_label().split("\n")[0]
    width = float(re.search(r'width="([\d.]+)mm"', svg).group(1))
    assert width >= box._caption_width(caption, box.Font_size) + 2 * box.OUTER_BORDER_MARGIN


def test_file_slug_keeps_a_portable_name() -> None:
    from boxes import file_slug
    assert file_slug("Clerc nain") == "Clerc-nain"
    assert file_slug("Élémentaire d'eau !") == "Elementaire-d-eau"


def test_game_scale_is_engraved_in_the_right_margin() -> None:
    box, svg = render("--Character_resource=test-human", "--Pet_resource=none", "--Font_font_as_path=0",
                      "--Scale=32mm")
    assert box.scale_label() == "32 mm" and ">32 mm<" in svg
    _, without = render("--Character_resource=test-human", "--Pet_resource=none", "--Font_font_as_path=0",
                        "--Scale=32mm", "--Scale_label=0")
    assert ">32 mm<" not in without


def test_date_uses_the_caption_font_centered_at_the_bottom() -> None:
    box, svg = render("--Character_resource=test-human", "--Pet_resource=none", "--Font_font_as_path=0",
                      "--Font_font=unifrakturCook", "--Text_text=Caption", "--Auto_label=0")
    texts = {m.group(3): (m.group(1), float(m.group(2))) for m in re.finditer(
        r'<text[^>]*font-family: ([^ ;]+)[^>]*matrix\( [^ ]+ [^ ]+ [^ ]+ [^ ]+ ([-\d.]+) [-\d.]+ \)">([^<]*)', svg)}
    caption, date = texts["Caption"], texts[box.REPRODUCIBLE_DATE_STAMP]
    assert date[0] == caption[0] == "unifrakturCook"
    assert date[1] == pytest.approx(caption[1])  # both centered on the board


@pytest.mark.parametrize("scale", ["28mm", "54mm"])
def test_scale_bar_measures_a_meter_at_the_game_scale(scale: str) -> None:
    box = miniature.MiniatureWorkshop()
    box.parseArgs([f"--Scale={scale}", "--Scale_bar=1m"])
    assert box.scale_bar(0.0) == (pytest.approx(box.eye_height() / miniature.EYE_HEIGHT), "1 m")
    box.parseArgs([f"--Scale={scale}", "--Scale_bar=50cm"])
    length, label = box.scale_bar(0.0) or (0.0, "")
    assert label == "50 cm" and length == pytest.approx(box.mm_per_meter() / 2)


def test_auto_scale_bar_fits_the_left_margin() -> None:
    box = miniature.MiniatureWorkshop()
    box.parseArgs(["--Scale=28mm", "--Scale_bar=auto"])
    meter = box.mm_per_meter()
    assert box.scale_bar(1000.0) == (pytest.approx(meter), "1 m")
    # Room for 50 cm and its label, not for 1 m and its label.
    room = box.scale_bar_extent(meter / 2, "50 cm")
    assert room < box.scale_bar_extent(meter, "1 m")
    assert box.scale_bar(room) == (pytest.approx(meter / 2), "50 cm")
    assert box.scale_bar(1.0) is None
    box.parseArgs(["--Scale_bar=none"])
    assert box.scale_bar(1000.0) is None


def test_scale_bar_is_engraved() -> None:
    _, svg = render("--Scale_bar=1m", "--Font_font_as_path=0")
    assert ">1 m<" in svg


def test_galleries_are_built_per_artist(tmp_path: Path) -> None:
    """The build renders the patchworks the web page shows on its artist step."""
    from boxes.generators.miniature import galleries

    (tmp_path / galleries.GALLERY_FOLDER).mkdir()
    stale = tmp_path / galleries.GALLERY_FOLDER / "gone-0.svg"
    stale.write_text("<svg/>")
    state = random.getstate()
    written = galleries.build_galleries(tmp_path, count=1)
    assert random.getstate() == state  # the seeds of the build stay in the build
    assert [p.name for p in written] == ["lofi-layers-0.svg", "test-0.svg"] and not stale.exists()
    assert galleries.built_galleries(tmp_path) == {"lofi-layers": ["lofi-layers-0.svg"], "test": ["test-0.svg"]}
    assert written[1].read_bytes() == galleries.render_gallery("test", "test-0")  # same seed, same file
    assert written[1].read_bytes().startswith(b"<?xml")
    # The patchwork chosen for an artist is copied as it is, and alone.
    chosen = galleries.discover_artists()[0].folder / galleries.FIXED_GALLERY
    assert written[0].read_bytes() == chosen.read_bytes()
    assert len(galleries.build_galleries(tmp_path, count=3)) == 1 + 3
