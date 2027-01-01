"""python -m pytest games"""

import json
import random
from urllib.parse import unquote

import pytest

import dungeon as d
import four
import play as github
from four import COLUMNS, EMPTY, GOBLIN, HERO, ROWS, NotAllowed
from play import new_state, play


@pytest.mark.parametrize("title", [
    "play: go A9", "play: go N1", "play: go", "play: coin 8", "play: coin 1; rm -rf /", "play: $(whoami)", "play:",
    "play: coin 1\nplay: coin 2", "hello", "play: go A1", "play: go G5", "play: go G2", "play: go G7"])
def test_strange_or_impossible_moves_change_nothing(title):
    state = new_state()
    with pytest.raises(NotAllowed):
        play(state, title, "somebody")
    assert state == new_state()


def test_walking_takes_the_gold_on_the_way():
    dungeon = d.new_dungeon()
    answer = d.go(dungeon, d.place_of("B6"), "ada")
    assert dungeon["hero"] == [5, 1]
    assert dungeon["gold"] == dungeon["heroes"]["ada"] == 6 - len(dungeon["gold_left"])
    assert answer.startswith("You walked to B6")


def beat(dungeon, letter, dice):
    while dungeon["life"][letter]:
        d.go(dungeon, d.PLACE[letter], "ada", dice)


def test_the_whole_game():
    dungeon, dice = d.new_dungeon(), random.Random(1)
    for letter in "1234":
        with pytest.raises(NotAllowed):
            d.go(dungeon, d.PLACE["F"], "ada")  # the door is still locked
        beat(dungeon, letter, dice)
    assert "door" in dungeon["log"][0]["what"]
    beat(dungeon, "F", dice)
    assert d.is_won(dungeon)
    xp = dungeon["xp"]
    d.go(dungeon, d.place_of("B6"), "bob")
    assert dungeon["floor"] == 2 and dungeon["life"]["1"] == 10 and dungeon["xp"] == xp


def test_the_hero_never_walks_through_walls_or_monsters():
    dungeon = d.new_dungeon()
    for way in d.all_ways(dungeon).values():
        for a, b in zip(way, way[1:]):
            assert b in d.neighbours(a) and d.can_walk(dungeon, b)


def board(*lines):
    return [EMPTY * COLUMNS] * (ROWS - len(lines)) + list(lines)


def test_the_goblin_takes_a_win_and_stops_ours():
    assert four.goblins_choice(board("hh.....", "ggg.hh.")) == 3
    assert four.goblins_choice(board("g......", "hhh.g..")) == 3


def test_we_can_win_and_the_next_coin_starts_again():
    state = new_state()
    state["four"]["board"] = board("ggg....", "hhh....")
    play(state, "play: coin 4", "ada")
    assert state["four"]["heroes"] == 1 and "won" in state["four"]["result"]
    play(state, "play: coin 1", "ada")
    coins = "".join(state["four"]["board"])
    assert (coins.count(HERO), coins.count(GOBLIN)) == (1, 1)


def test_a_full_column_is_refused():
    state = new_state()
    state["four"]["board"] = [c + "......" for c in "hghghg"]
    with pytest.raises(NotAllowed):
        play(state, "play: coin 1", "ada")


def test_many_random_games_end_properly():
    dice, state = random.Random(2), new_state()
    game = state["four"]
    while game["heroes"] + game["goblin"] + game["draws"] < 15:
        free = [c for c in range(COLUMNS) if game["result"] or game["board"][0][c] == EMPTY]
        play(state, f"play: coin {dice.choice(free) + 1}", "ada")
        coins = "".join(game["board"])
        assert 0 <= coins.count(HERO) - coins.count(GOBLIN) <= 1


@pytest.fixture
def copy(tmp_path, monkeypatch):
    """A README and a state to play with."""
    text = github.README.read_text(encoding="utf-8")
    monkeypatch.setattr(github, "README", tmp_path / "README.md")
    monkeypatch.setattr(github, "STATE", tmp_path / "state.json")
    github.README.write_text(text, encoding="utf-8")
    return github.README


def buttons(readme):
    return [unquote(part.split("&")[0]) for part in readme.read_text(encoding="utf-8").split("issues/new?title=")[1:]]


def test_every_button_works_at_every_moment_of_the_game(copy):
    random.seed(3)  # the hero's dice, so that this test always plays the same game
    state, dice, moves = new_state(), random.Random(3), 0
    while state["dungeon"]["floor"] < 2 or moves < 50:  # by then we have seen the dragon and its chest too
        moves += 1
        github.draw(state)
        titles = buttons(copy)
        for title in titles:
            play(json.loads(json.dumps(state)), title, "ada")
        before = copy.read_text(encoding="utf-8")
        github.draw(state)
        assert copy.read_text(encoding="utf-8") == before
        fights = [t for t in titles if "go" in t and d.monster_at(d.place_of(t.split()[-1]))]
        play(state, dice.choice(fights + [dice.choice(titles)]), "ada")


def test_waiting_moves_are_done_saved_and_answered(copy, monkeypatch):
    monkeypatch.setattr(github.sys, "argv", ["play.py"])
    commands = []

    def run(*command):
        commands.append(command)
        if command[:3] == ("gh", "issue", "list"):
            return json.dumps([{"number": n, "title": t, "author": {"login": "ada"}} for n, t in
                               ((9, "play: coin 2"), (7, "play: go B7"), (8, "A real question"), (10, "play: nonsense"))])
        return "something changed"

    monkeypatch.setattr(github, "run", run)
    github.main()
    saved = json.loads(github.STATE.read_text())
    assert saved["dungeon"]["heroes"]["ada"] > 0 and saved["four"]["board"][-1][1] == HERO
    assert [c[:4] for c in commands[1:]] == [("git", "status", "--porcelain"),
                                             ("git", "commit", "--all", "--message"), ("git", "push"),
                                             ("gh", "issue", "close", "7"), ("gh", "issue", "close", "9"),
                                             ("gh", "issue", "close", "10")]
