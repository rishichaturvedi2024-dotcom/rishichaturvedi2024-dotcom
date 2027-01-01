"""Runs on GitHub when a visitor drops a disc. See .github/workflows/play.yml.

A README can't run code, but it can hold links. Every column of the board opens a
new issue with the move in its title. This program does all waiting moves, writes
the new README and closes the issues with an answer.

    python games/play.py            do all waiting moves (needs the GitHub program `gh`)
    python games/play.py --draw     only write the README again
"""

import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from rules import BOT, EMPTY, VISITOR, NotAllowed, drop_disc, new_four

HERE = Path(__file__).parent
README = HERE.parent / "README.md"
STATE = HERE / "state.json"
REPO = "rishichaturvedi2024-dotcom/rishichaturvedi2024-dotcom"
MOVE = re.compile(r"play: column ([1-7])")


def play(game, title):
    """Do the move in the title of an issue. Returns what we tell the player."""
    move = MOVE.fullmatch(title.strip())
    if not move:
        raise NotAllowed("I don't know that move. Please click on the board on my profile.")
    return drop_disc(game, int(move[1]) - 1)


# ---- Drawing

def button(column, picture):
    """A picture that opens a new issue with this move in its title."""
    text = quote("Press the green Create button. Reload the profile after half a minute.")
    return f'<a href="https://github.com/{REPO}/issues/new?title={quote(f"play: column {column}")}&amp;body={text}">{picture}</a>'


def draw_board(game):
    names = {VISITOR: ("you", "visitor"), BOT: ("bot", "bot"), EMPTY: ("empty", "empty")}
    rows = []
    for line in game["board"]:
        row = ""
        for c, disc in enumerate(line):
            name, alt = names[disc]
            # align="top" closes the gap that text lines would leave between two rows.
            picture = f'<img src="games/tiles/{name}.svg" alt="Column {c + 1}, {alt}" width="44" align="top">'
            full = game["board"][0][c] != EMPTY and not game["result"]
            row += picture if full else button(c + 1, picture)
        rows.append(row)
    return "<br>\n".join(rows) + (f"\n\n{game['result'] or 'Your turn.'} Visitors {game['visitors']}, "
                                  f"bot {game['bot']}, draws {game['draws']}.")


def draw(game):
    """Put the new board between the markers in the README and leave the rest alone."""
    text = README.read_text(encoding="utf-8")
    start, end = "<!-- board -->", "<!-- end of board -->"
    before, rest = text.split(start)
    README.write_text(f"{before}{start}\n\n{draw_board(game)}\n\n{end}{rest.split(end)[1]}",
                      encoding="utf-8", newline="\n")


# ---- GitHub

def run(*command):
    # A list, never a shell: an issue title is text from a stranger.
    return subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8").stdout


def waiting_moves():
    issues = json.loads(run("gh", "issue", "list", "--state", "open", "--limit", "100", "--json", "number,title"))
    return sorted((i for i in issues if i["title"].startswith("play:")), key=lambda i: i["number"])


def main():
    game = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else new_four()
    answers = []
    for issue in [] if "--draw" in sys.argv else waiting_moves():
        try:
            answer = play(game, issue["title"])
        except NotAllowed as problem:
            answer = str(problem)
        answers.append((issue["number"], answer))
    STATE.write_text(json.dumps(game, indent=1) + "\n", encoding="utf-8", newline="\n")
    draw(game)
    if answers:
        # Save first, then answer. If saving fails, the moves simply stay open for the next time.
        if run("git", "status", "--porcelain"):
            run("git", "commit", "--all", "--message", "A visitor played")
            run("git", "push")
        for number, answer in answers:
            run("gh", "issue", "close", str(number), "--comment",
                f"{answer}\n\n[Back to the profile](https://github.com/{REPO.split('/')[0]})")


if __name__ == "__main__":
    main()
