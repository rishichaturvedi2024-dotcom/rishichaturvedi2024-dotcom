"""python -m pytest games"""

import json
import random
from urllib.parse import unquote

import pytest

import play as github
import rules
from rules import BOT, COLUMNS, EMPTY, ROWS, VISITOR, NotAllowed, new_four


@pytest.mark.parametrize("title", ["play: column 0", "play: column 8", "play: column 1; rm -rf /", "play: $(whoami)",
                                   "play:", "play: column 1\nplay: column 2", "hello"])
def test_strange_titles_change_nothing(title):
    game = new_four()
    with pytest.raises(NotAllowed):
        github.play(game, title)
    assert game == new_four()


def board(*lines):
    return [EMPTY * COLUMNS] * (ROWS - len(lines)) + list(lines)


def test_the_bot_takes_a_win_and_stops_ours():
    assert rules.bots_choice(board("vv.....", "bbb.vv.")) == 3
    assert rules.bots_choice(board("b......", "vvv.b..")) == 3


def test_we_can_win_and_the_next_disc_starts_again():
    game = new_four()
    game["board"] = board("bbb....", "vvv....")
    github.play(game, "play: column 4")
    assert game["visitors"] == 1 and "won" in game["result"]
    github.play(game, "play: column 1")
    discs = "".join(game["board"])
    assert (discs.count(VISITOR), discs.count(BOT)) == (1, 1)


@pytest.fixture
def copy(tmp_path, monkeypatch):
    """A README and a state to play with."""
    text = github.README.read_text(encoding="utf-8")
    monkeypatch.setattr(github, "README", tmp_path / "README.md")
    monkeypatch.setattr(github, "STATE", tmp_path / "state.json")
    github.README.write_text(text, encoding="utf-8")
    return github.README


def test_every_button_works_during_many_games(copy):
    game, dice = new_four(), random.Random(2)
    while game["visitors"] + game["bot"] + game["draws"] < 10:
        github.draw(game)
        titles = {unquote(part.split("&")[0]) for part in copy.read_text(encoding="utf-8").split("new?title=")[1:]}
        for title in titles:
            github.play(json.loads(json.dumps(game)), title)
        github.play(game, dice.choice(sorted(titles)))
        discs = "".join(game["board"])
        assert 0 <= discs.count(VISITOR) - discs.count(BOT) <= 1


def test_waiting_moves_are_done_saved_and_answered(copy, monkeypatch):
    monkeypatch.setattr(github.sys, "argv", ["play.py"])
    commands = []

    def run(*command):
        commands.append(command)
        if command[:3] == ("gh", "issue", "list"):
            return json.dumps([{"number": n, "title": t} for n, t in
                               ((9, "play: nonsense"), (7, "play: column 2"), (8, "A real question"))])
        return "something changed"

    monkeypatch.setattr(github, "run", run)
    github.main()
    assert json.loads(github.STATE.read_text())["board"][-1][1] == VISITOR
    assert [c[:4] for c in commands[1:]] == [("git", "status", "--porcelain"),
                                             ("git", "commit", "--all", "--message"), ("git", "push"),
                                             ("gh", "issue", "close", "7"), ("gh", "issue", "close", "9")]
