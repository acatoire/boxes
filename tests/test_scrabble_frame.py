"""ScrabbleFrame: crossword layout of a word list and its tiles."""
from __future__ import annotations

import pytest

from boxes.generators.game.scrabble_frame import POINTS, ScrabbleFrame
from boxes.generators.game.scrabble_frame._backing import hole_outlines
from boxes.generators.game.scrabble_frame._layout import Layout, arrange, normalize_words


def assert_valid(layout: Layout) -> None:
    """Every word reads in the grid, and no other run of 2+ letters exists."""
    grid = layout.cells
    runs: set[tuple[int, int, bool, str]] = set()
    for horizontal in (True, False):
        for (r, c) in grid:
            before = (r, c - 1) if horizontal else (r - 1, c)
            if before in grid:
                continue
            word, cell = "", (r, c)
            while cell in grid:
                word += grid[cell]
                cell = (cell[0], cell[1] + 1) if horizontal else (cell[0] + 1, cell[1])
            if len(word) > 1:
                runs.add((r, c, horizontal, word))
    expected = {(p.row, p.col, p.horizontal, p.word) for p in layout.placements}
    assert runs == expected


def test_normalize_words() -> None:
    assert normalize_words("Léo, Chloé;  zoé\nLEO\n\nJean-Marc") == ["LEO", "CHLOE", "ZOE", "JEANMARC"]


def test_simple_cross() -> None:
    layout = arrange(["MAMAN", "PAPA"])
    assert_valid(layout)
    assert layout.unplaced == []
    assert (layout.rows, layout.cols) == (4, 5)
    assert len(layout.cells) == 8


def test_word_without_shared_letter_is_reported() -> None:
    layout = arrange(["ALICE", "BOB"])
    assert [p.word for p in layout.placements] == ["ALICE"]
    assert layout.unplaced == ["BOB"]


def test_repeated_letters_and_family() -> None:
    words = normalize_words("Axel, Marie, Léo, Emma, Hugo, Chloé")
    layout = arrange(words)
    assert_valid(layout)
    assert layout.unplaced == []
    assert layout.rows * layout.cols <= 35


def test_stable_result() -> None:
    words = ["PAPA", "MAMAN", "LUCIE", "THEO", "ZOE", "NOAH", "GABRIEL", "LOUISE"]
    first = arrange(words).as_text()
    assert arrange(list(words)).as_text() == first
    assert_valid(arrange(words))


def test_empty_list() -> None:
    layout = arrange([])
    assert layout.cells == {} and layout.unplaced == []


@pytest.mark.parametrize("edition", ["fr", "en"])
def test_points_cover_alphabet(edition: str) -> None:
    assert sorted(POINTS[edition]) == [chr(c) for c in range(ord("A"), ord("Z") + 1)]


def render(*args: str) -> str:
    box = ScrabbleFrame()
    box.parseArgs(list(args))
    box.metadata["reproducible"] = True
    box.open()
    box.render()
    return box.close().getvalue().decode()


def test_one_tile_per_grid_cell() -> None:
    svg = render("--words=MAMAN,PAPA", "--points=none", "--plan=0", "--Font_font_as_path=0")
    # 8 tiles: MAMAN (5) + PAPA (4) sharing one A.
    assert svg.count(">M<") == 2 and svg.count(">A<") == 3 and svg.count(">P<") == 2


def rounded(outline: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(round(x, 6), round(y, 6)) for x, y in outline]


def test_hole_of_a_single_word() -> None:
    # One rectangle around the tiles, *play* away from them.
    assert [rounded(o) for o in hole_outlines({(0, 0), (0, 1), (0, 2)}, 1, 20, 1, 0.2)] == [
        [(-0.2, -0.2), (-0.2, 19.2), (59.2, 19.2), (59.2, -0.2)]]


def test_crossing_words_share_one_hole() -> None:
    # .B.
    # .O.   an upside-down T, inner corners moved like the outer ones
    # ABC
    cells = {(2, 0), (2, 1), (2, 2), (1, 1), (0, 1)}
    (outline,) = hole_outlines(cells, 3, 10, 1, 0.2)
    assert rounded(outline) == [
        (-0.2, -0.2), (-0.2, 9.2), (9.8, 9.2), (9.8, 29.2),
        (19.2, 29.2), (19.2, 9.2), (29.2, 9.2), (29.2, -0.2)]


def test_tiles_touching_at_a_corner_keep_separate_holes() -> None:
    outlines = hole_outlines({(0, 0), (1, 1)}, 2, 10, 1, 0.2)
    assert len(outlines) == 2 and all(len(o) == 4 for o in outlines)


@pytest.mark.parametrize("backing", ["engraved", "holes"])
def test_backing(backing: str) -> None:
    svg = render("--words=MAMAN,PAPA", f"--backing={backing}", "--plan=0", "--Font_font_as_path=0")
    assert "Backing enlarged" not in svg
    # The backing shows the letter of each place, in the annotation color.
    assert svg.count(">M<") == 4


def test_backing_grows_with_the_grid() -> None:
    svg = render("--words=MAMAN,PAPA", "--backing=holes", "--frame_width=50", "--frame_height=50",
                 "--Font_font_as_path=0")
    assert "Backing enlarged to 118 x 98 mm" in svg
