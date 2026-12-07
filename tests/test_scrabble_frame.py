"""ScrabbleFrame: crossword layout of a word list and its tiles."""
from __future__ import annotations

import pytest

from boxes.generators.game.scrabble_frame import POINTS, ScrabbleFrame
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
