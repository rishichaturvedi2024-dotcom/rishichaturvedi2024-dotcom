"""Runs on GitHub when a visitor makes a move. See .github/workflows/play.yml.

A README can't run code, but it can hold links. Every link in the games opens a
new issue with the move in its title. This program does all waiting moves, writes
the new README and closes the issues with an answer.

    python games/play.py            do all waiting moves (needs the GitHub program `gh`)
    python games/play.py --draw     only write the README again
"""

import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from rules import (CHIP, COLUMNS, LAMP_COLUMNS, LAMP_ROWS, STORY, VISITOR, NotAllowed,
                   new_state, play)

HERE = Path(__file__).parent
README = HERE.parent / "README.md"
STATE = HERE / "state.json"
REPO = "rishichaturvedi2024-dotcom/rishichaturvedi2024-dotcom"


# ---- Drawing

def tile(name, alt, size):
    return f'<img src="games/tiles/{name}.svg" alt="{alt}" {size}>'


def button(move, picture):
    """A picture that opens a new issue with this move in its title."""
    text = quote("Just press the green Create button. In about half a minute, reload the profile.")
    return f'<a href="https://github.com/{REPO}/issues/new?title={quote("play: " + move)}&amp;body={text}">{picture}</a>'


def draw_plug(plug):
    sockets = "".join(
        button(f"plug {worker}", tile(f"worker-{worker}", f"Pull the plug of worker {worker}", 'width="24%"')) if worker
        else tile("spare", "The spare", 'width="24%"')
        for worker in plug["sockets"])
    words = [(tile("mark", "(plug pulled here)", 'height="20"') + " " if n in plug["marks"] else "") + word
             for n, word in enumerate(STORY[:plug["words"]])]
    end = " **The end.** The next pull starts the story again." if plug["words"] == len(STORY) else " ..."
    count = f"{plug['pulls']} plug{'' if plug['pulls'] == 1 else 's'} pulled so far, 0 words lost."
    return f"{sockets}\n\n> {' '.join(words)}{end}\n\n{count}"


def draw_lamps(lamps):
    return "<br>\n".join(
        "".join(button(f"lamp {row}{n + 1}", tile("lamp-on" if light == "#" else "lamp-off",
                                                   f"Lamp {row}{n + 1}, {'on' if light == '#' else 'off'}", 'width="33"'))
                for n, light in enumerate(line))
        for row, line in zip(LAMP_ROWS, lamps))


def draw_four(four):
    names = {VISITOR: ("you", "visitor"), CHIP: ("chip", "chip")}
    rows = ["".join(button(f"drop {c + 1}", tile("drop", f"Drop a coin in column {c + 1}", 'width="44"'))
                    for c in range(COLUMNS))]
    for line in four["board"]:
        rows.append("".join(button(f"drop {c + 1}", tile(*names.get(coin, ("hole", "empty")), 'width="44"'))
                            for c, coin in enumerate(line)))
    score = f"Visitors {four['visitors']}, chip {four['chip']}, draws {four['draws']}."
    return "<br>\n".join(rows) + f"\n\n{four['result'] or 'Your turn.'} {score}"


def draw_players(players):
    if not players:
        return "Nobody has played yet. Be the first!"
    return "Last players: " + ", ".join(
        f"[{p['name']}](https://github.com/{p['name']}) {p['move']}" for p in players) + "."


def draw(state):
    """Put the new pictures between the markers in the README and leave the rest alone."""
    text = README.read_text(encoding="utf-8")
    for name, picture in (("plug", draw_plug(state["plug"])), ("lamps", draw_lamps(state["lamps"])),
                          ("four", draw_four(state["four"])), ("players", draw_players(state["players"]))):
        start, end = f"<!-- {name} -->", f"<!-- end of {name} -->"
        before, rest = text.split(start)
        after = rest.split(end)[1]
        text = f"{before}{start}\n{picture}\n{end}{after}"
    README.write_text(text, encoding="utf-8", newline="\n")


# ---- GitHub

def run(*command):
    # A list, never a shell: an issue title is text from a stranger.
    return subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8").stdout


def waiting_moves():
    issues = json.loads(run("gh", "issue", "list", "--state", "open", "--limit", "100",
                            "--json", "number,title,author"))
    return sorted((i for i in issues if i["title"].startswith("play:")), key=lambda i: i["number"])


def main():
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else new_state()
    answers = []
    for issue in [] if "--draw" in sys.argv else waiting_moves():
        try:
            answer = play(state, issue["title"], issue["author"]["login"])
        except NotAllowed as problem:
            answer = str(problem)
        answers.append((issue["number"], answer))
    STATE.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8", newline="\n")
    draw(state)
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
