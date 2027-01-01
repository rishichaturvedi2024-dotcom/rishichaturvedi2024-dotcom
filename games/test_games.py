"""python -m pytest games"""

import json
import random

import pytest

import play as github
import rules
from rules import CHIP, COLUMNS, EMPTY, ROWS, STORY, VISITOR, NotAllowed, new_state, play


@pytest.mark.parametrize("title", [
    "play: plug 0", "play: plug 4", "play: lamp G1", "play: lamp A0", "play: lamp A11", "play: drop 8",
    "play: drop 1; rm -rf /", "play: $(whoami)", "play:", "play: drop 1\nplay: drop 2", "hello"])
def test_strange_titles_change_nothing(title):
    state = new_state()
    with pytest.raises(NotAllowed):
        play(state, title, "somebody")
    assert state == new_state()


def test_the_story_is_told_completely_however_the_plugs_are_pulled():
    dice, state = random.Random(1), new_state()
    plug, told = state["plug"], 0
    while not plug["stories"]:
        play(state, f"play: plug {dice.randint(1, 3)}", "somebody")
        assert sorted(plug["sockets"]) == [0, 1, 2, 3]
        told = max(told, plug["words"])
    assert told == len(STORY)
    assert plug["words"] == rules.WORDS_PER_PULL and plug["marks"] == []


def test_a_lamp_goes_on_and_off():
    state = new_state()
    before = list(state["lamps"])
    play(state, "play: lamp F10", "somebody")
    assert state["lamps"] != before
    play(state, "play: lamp F10", "somebody")
    assert state["lamps"] == before


def board(*lines):
    return [EMPTY * COLUMNS] * (ROWS - len(lines)) + list(lines)


def test_the_chip_takes_a_win_and_stops_ours():
    assert rules.chips_choice(board("vv.....", "ccc.vv.")) == 3
    assert rules.chips_choice(board("c......", "vvv.c..")) == 3


def test_we_can_win_and_the_next_coin_starts_again():
    state = new_state()
    state["four"]["board"] = board("ccc....", "vvv....")
    play(state, "play: drop 4", "somebody")
    assert state["four"]["visitors"] == 1 and "won" in state["four"]["result"]
    play(state, "play: drop 1", "somebody")
    coins = "".join(state["four"]["board"])
    assert (coins.count(VISITOR), coins.count(CHIP)) == (1, 1)


def test_a_full_column_is_refused():
    state = new_state()
    state["four"]["board"] = ["v......", "c......", "v......", "c......", "v......", "c......"]
    with pytest.raises(NotAllowed):
        play(state, "play: drop 1", "somebody")


def test_many_random_games_end_properly():
    dice, state = random.Random(2), new_state()
    four = state["four"]
    while four["visitors"] + four["chip"] + four["draws"] < 15:
        free = [c for c in range(COLUMNS) if four["result"] or four["board"][0][c] == EMPTY]
        play(state, f"play: drop {dice.choice(free) + 1}", "somebody")
        coins = "".join(four["board"])
        assert 0 <= coins.count(VISITOR) - coins.count(CHIP) <= 1


def test_every_button_in_the_readme_is_a_move_we_know(tmp_path, monkeypatch):
    copy = tmp_path / "README.md"
    copy.write_text(github.README.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(github, "README", copy)
    github.draw(new_state())
    text = copy.read_text(encoding="utf-8")
    from urllib.parse import unquote
    titles = [unquote(part.split("&")[0]) for part in text.split("issues/new?title=")[1:]]
    assert len(titles) == 3 + 60 + 7 * 7
    for title in titles:
        play(new_state(), title, "somebody")
    once = text
    github.draw(new_state())
    assert copy.read_text(encoding="utf-8") == once


def test_waiting_moves_are_done_saved_and_answered(tmp_path, monkeypatch):
    copy, state = tmp_path / "README.md", tmp_path / "state.json"
    copy.write_text(github.README.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(github, "README", copy)
    monkeypatch.setattr(github, "STATE", state)
    monkeypatch.setattr(github.sys, "argv", ["play.py"])
    commands = []

    def run(*command):
        commands.append(command)
        if command[:3] == ("gh", "issue", "list"):
            return json.dumps([{"number": n, "title": t, "author": {"login": "ada"}} for n, t in
                               ((9, "play: lamp A1"), (7, "play: plug 2"), (8, "A real question"), (10, "play: nonsense"))])
        return "something changed"

    monkeypatch.setattr(github, "run", run)
    github.main()
    saved = json.loads(state.read_text())
    assert saved["plug"]["sockets"] == [1, 0, 3, 2] and saved["lamps"][0][0] == "#"
    assert [c[:4] for c in commands[1:]] == [("git", "status", "--porcelain"),
                                             ("git", "commit", "--all", "--message"), ("git", "push"),
                                             ("gh", "issue", "close", "7"), ("gh", "issue", "close", "9"),
                                             ("gh", "issue", "close", "10")]
