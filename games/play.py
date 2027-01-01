"""Runs on GitHub when a visitor makes a move. See .github/workflows/play.yml.

A README can't run code, but it can hold links. Every link in the games opens a
new issue with the move in its title. This program does all waiting moves, writes
the new README and closes the issues with an answer.

    python games/play.py            do all waiting moves (needs the GitHub program `gh`)
    python games/play.py --draw     only write the README again
"""

import json
import math
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import dungeon as d
from four import EMPTY, GOBLIN, HERO, NotAllowed, drop_coin, new_four

HERE = Path(__file__).parent
README = HERE.parent / "README.md"
STATE = HERE / "state.json"
REPO = "rishichaturvedi2024-dotcom/rishichaturvedi2024-dotcom"
TORCHES = [(0, 2), (0, 6), (0, 10), (4, 4), (4, 8)]
MOVE = re.compile(r"play: (?:go ([A-M][1-8])|coin ([1-7]))")

# What every monster really is: a project of mine.
PROJECTS = {
    "1": ("pull-the-plug", "Pull the Plug", "Splits a language model over several computers. When one dies in the "
          "middle of a sentence, the answer goes on, word for word the same."),
    "2": ("customer_support_system", "Support assistant", "An AI answers questions on your own computer, but only a "
          "person can give a refund. Spots 116 of 120 requests that need one, in public test data."),
    "3": ("Solar-Panel-Efficiency-Optimizer", "Solar fault monitor", "Tells a passing cloud from a broken panel. Finds "
          "74% of faults within 10 daylight hours, the usual way finds 39%. Real weather, simulated faults."),
    "4": ("llm-gnn-or-scheduler", "Operating room scheduler", "Cuts overtime from 482 to 215 minutes a day, on 150 "
          "simulated hospital days."),
}


def new_state():
    return {"dungeon": d.new_dungeon(), "four": new_four()}


def play(state, title, player):
    """Do the move in the title of an issue. Returns what we tell the player."""
    move = MOVE.fullmatch(title.strip())
    if not move:
        raise NotAllowed("I don't know that move. Please click on the pictures on my profile.")
    place, column = move.groups()
    if place:
        return d.go(state["dungeon"], d.place_of(place), player)
    return drop_coin(state["four"], int(column) - 1)


# ---- Drawing

def tile(name, alt, width):
    # align="top" closes the gap that text lines would leave between two rows.
    return f'<img src="games/tiles/{name}.svg" alt="{alt}" width="{width}" align="top">'


def button(move, picture):
    """A picture that opens a new issue with this move in its title."""
    text = quote("Press the green Create button. Reload the profile after half a minute.")
    return f'<a href="https://github.com/{REPO}/issues/new?title={quote("play: " + move)}&amp;body={text}">{picture}</a>'


def bar(value, full, length=10):
    filled = math.ceil(length * value / full) if value < full / 2 else length * value // full
    return "█" * filled + "░" * (length - filled)


def draw_tile(dungeon, place, ways):
    here, name, letter = d.MAP[place[0]][place[1]], d.name_of(place), d.monster_at(place)
    if here == "#":
        return tile("torch", "torch", "7.6%") if place in TORCHES else tile("wall", "wall", "7.6%")
    if list(place) == dungeon["hero"]:
        return tile("hero", "the hero", "7.6%")
    if letter and dungeon["life"][letter]:
        monster = d.MONSTERS[letter]
        picture = tile(monster["tile"], f"Fight {monster['name']}", "7.6%")
        return button(f"go {name}", picture) if any(n in ways for n in d.neighbours(place)) else picture
    if letter:
        link = f"https://github.com/{REPO.split('/')[0]}/{PROJECTS[letter][0]}" if letter in PROJECTS \
            else "mailto:rishichaturvedi2746@gmail.com"
        return f'<a href="{link}">{tile("chest", "Open the chest", "7.6%")}</a>'
    if place == d.DOOR:
        picture = tile("open-door" if d.door_is_open(dungeon) else "door", "door", "7.6%")
    else:
        gold = list(place) in dungeon["gold_left"]
        picture = tile("coin" if gold else "floor", f"Walk to {name}{', gold' if gold else ''}", "7.6%")
    return button(f"go {name}", picture) if place in ways or d.is_won(dungeon) else picture


def draw_dungeon(dungeon):
    ways = d.all_ways(dungeon)
    rows = ["".join(draw_tile(dungeon, (r, c), ways) for c in range(len(line))) for r, line in enumerate(d.MAP)]
    level, xp = divmod(dungeon["xp"], d.XP_PER_LEVEL)
    lines = [f"**Floor {dungeon['floor']}** &nbsp; Level {level + 1} &nbsp; "
             f"`{bar(xp, d.XP_PER_LEVEL)}` {xp}/{d.XP_PER_LEVEL} XP &nbsp; {dungeon['gold']} gold"]
    if d.is_won(dungeon):
        lines.append("**The dragon is beaten!** Open its chest to write to me. Click anywhere else to start the next floor.")
    for entry in dungeon["log"]:
        lines.append(f"[{entry['name']}](https://github.com/{entry['name']}) {entry['what']}")
    if not dungeon["log"]:
        lines.append("Nobody has moved yet. Be the first hero!")
    return "<br>\n".join(rows) + "\n\n" + "<br>\n".join(lines)


def draw_monsters(dungeon):
    lines = ["| Monster | The real project |", "| --- | --- |"]
    for letter, monster in d.MONSTERS.items():
        life = dungeon["life"][letter]
        status = f"`{bar(life, monster['life'], 8)}` {life}/{monster['life']}" if life else "Beaten, its chest is open"
        if letter in PROJECTS:
            repo, name, text = PROJECTS[letter]
            project = f"**[{name}](https://github.com/{REPO.split('/')[0]}/{repo})**<br>{text}"
        else:
            project = ("**Summer 2027**<br>I'm looking for a software or AI internship in India. "
                       "[Help me beat this one](mailto:rishichaturvedi2746@gmail.com)")
        picture = f'<img src="games/tiles/{monster["tile"] if life else "chest"}.svg" alt="{monster["name"]}" width="64">'
        lines.append(f"| {picture}<br>**{monster['name']}**<br>{status} | {project} |")
    return "\n".join(lines)


def draw_heroes(dungeon):
    best = sorted(dungeon["heroes"].items(), key=lambda hero: -hero[1])[:5]
    if not best:
        return "The hall is empty. Every hit and every piece of gold gives you XP."
    return "\n".join(["| | Hero | XP |", "| --- | --- | --- |"]
                     + [f"| {n} | [{name}](https://github.com/{name}) | {xp} |" for n, (name, xp) in enumerate(best, 1)])


def draw_four(four):
    pictures = {HERO: ("your-coin", "your coin"), GOBLIN: ("goblin-coin", "the goblin's coin")}
    rows = []
    for line in four["board"]:
        row = ""
        for c, coin in enumerate(line):
            picture = tile(*pictures.get(coin, ("hole", f"Column {c + 1}")), "44")
            full = four["board"][0][c] != EMPTY and not four["result"]
            row += picture if full else button(f"coin {c + 1}", picture)
        rows.append(row)
    return "<br>\n".join(rows) + (f"\n\n{four['result'] or 'Your turn.'} Heroes {four['heroes']}, "
                                  f"goblin {four['goblin']}, draws {four['draws']}.")


def draw(state):
    """Put the new pictures between the markers in the README and leave the rest alone."""
    text = README.read_text(encoding="utf-8")
    for name, picture in (("dungeon", draw_dungeon(state["dungeon"])), ("monsters", draw_monsters(state["dungeon"])),
                          ("heroes", draw_heroes(state["dungeon"])), ("four", draw_four(state["four"]))):
        start, end = f"<!-- {name} -->", f"<!-- end of {name} -->"
        before, rest = text.split(start)
        text = f"{before}{start}\n\n{picture}\n\n{end}{rest.split(end)[1]}"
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
                f"{answer}\n\n[Back to the dungeon](https://github.com/{REPO.split('/')[0]})")


if __name__ == "__main__":
    main()
