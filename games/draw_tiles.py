"""Draws the pixel art in games/tiles. Only needed after changing a picture:  python games/draw_tiles.py

Every letter is one pixel. Most pictures are only the left half, the right half is its mirror image.
"""

from pathlib import Path

COLOURS = {"k": "#141821", "s": "#8fa3b3", "S": "#dbe5ec", "f": "#f0bd90", "r": "#c8402f", "R": "#8f2a20",
           "b": "#7a4a2b", "w": "#f4f7f8", "W": "#c3d3de", "d": "#b98d5a", "D": "#8a6239", "g": "#5fae5a",
           "G": "#3a7a3f", "p": "#8d3b57", "P": "#5f2740", "o": "#f08c3a", "y": "#ffd34d", "Y": "#c98a1b",
           "1": "#2a3542", "2": "#33414f", "3": "#222b36", "4": "#5d7285", "5": "#43566a", "6": "#708a9e"}

FLOOR = ["1" * 16] * 2 + ["1121111111111111"] + ["1" * 16] * 4 + ["1111111111121111"] + ["1" * 16] * 4 + \
        ["1111211111111111"] + ["1" * 16] * 2 + ["3" * 16]
WALL = ["6666666666666666", "4444444444444444", "4444444444444444", "5555555555555555",
        "3333333333333333", "5555555355555555", "5444445354444455", "5444445354444455", "5555555355555555",
        "3333333333333333", "5553555555535555", "4453544444535444", "4453544444535444", "5553555555535555",
        "3333333333333333", "3333333333333333"]

HALVES = {
    "hero": [".....kkk", "....kssS", "...kssSS", "...kssSS", "...kkkkk", "...kfkff", "...kffff", "....kkkk",
             "...krrrr", "..ksrrrr", "..kskrrr", "..kfkbbb", "...kkrrr", "....kssk", "....kbbk", "....kkkk"],
    "blackout": ["........", ".....kkk", "....kwww", "...kwwww", "..kwwwww", "..kwkkww", "..kwkkww", "..kwwwww",
                 "..kwwwkk", "..kwwwkk", "..kwwwww", "..kWwwww", "..kWWwww", "..kWkWWk", "...k.kk.", "........"],
    "customer": ["..k.....", "..kk....", "..kRkkkk", "...krrrr", "..krrrrr", "..krkkrr", "..krwkkr", "..krrwrr",
                 "..krrrrr", "..krkkkk", "..krkwkw", "...kRrrr", "....kkkk", "...kRrRr", "...kkkk.", "........"],
    "dust": ["........", "........", ".....kkk", "....kddd", "...kdddd", "..kddddd", "..kdkkdd", ".kddwkdd",
             ".kdddddd", ".kdddkkk", "kddddddd", "kdDddddD", "kDDDddDD", ".kDDDDDD", "..kkkkkk", "........"],
    "overtime": [".....kkk", "...kkggg", "..kggggg", ".kgggwww", ".kggwwww", ".kgwwwwk", ".kgwwwwk", ".kgwwwwk",
                 ".kgwwwwk", ".kggwwww", ".kgggwww", "..kggggg", "...kGGGG", "...kGkkk", "...kkk..", "........"],
    "boss": ["k....k..", "kk...kk.", "kpk..kyk", "kppk.kpp", "kpppkppp", "kPppkppp", ".kPpkyyp", ".kPkpkyp",
             "..kkpppp", "...kpppk", "...kwkwk", "..kkpppp", ".kPkppoo", ".kPkppoo", "..kkPpoo", "...kkkkk"],
    "chest": ["........", "........", "..kkkkkk", ".kbbbbbb", ".kbDDDDD", ".kkkkkkk", ".kyyoyyy", ".kyyyyoy",
              ".kkkkkkk", ".kbbbbbk", ".kbDDDky", ".kbDDDky", ".kbbbbbk", ".kkkkkkk", "........", "........"],
    "coin": ["........"] * 4 + [".....kkk", "....kyyy", "...kyyYY", "...kyyYy", "...kyyYy", "...kyyYY",
                                "....kyyy", ".....kkk"] + ["........"] * 4,
    "door": ["44444444", "4kkkkkkk", "4kDbbbDb", "4kDbbbDb", "4kyyyyyy", "4kDbbbDb", "4kDbbbDb", "4kDbbbDk",
             "4kDbbbky", "4kDbbbky", "4kDbbbDk", "4kyyyyyy", "4kDbbbDb", "4kDbbbDb", "4kDbbbDb", "33333333"],
    "goblin-coin": ["........", ".....kkk", "...kkggg", "..kggggg", ".kgggggg", ".kgkkggg", ".kgwkggg", ".kgggggG",
                    ".kgggggg", ".kggkkkk", ".kgggwkw", "..kggggg", "...kkggg", ".....kkk", "........", "........"],
    "your-coin": ["........", ".....kkk", "...kkyyy", "..kyyyyy", ".kyyyYYY", ".kyyYyyy", ".kyyYyyy", ".kyyYyyy",
                  ".kyyYyyy", ".kyyYyyy", ".kyyyYYY", "..kyyyyy", "...kkyyy", ".....kkk", "........", "........"],
}
SWORD = [(13, 3, "S"), (13, 4, "S"), (13, 5, "S"), (13, 6, "S"), (13, 7, "S"), (13, 8, "S"), (13, 9, "S"),
         (12, 10, "y"), (13, 10, "y"), (14, 10, "y"), (13, 11, "b")]
TORCH = ["......o.........", ".....oyo........", ".....oyo........", "....oyyyo.......", "....oywyo.......",
         ".....ooo........"]


def pixels(lines, left=0, top=0):
    """One rectangle for every row of equal pixels."""
    parts = []
    for y, line in enumerate(lines):
        x = 0
        while x < len(line):
            end = x
            while end < len(line) and line[end] == line[x]:
                end += 1
            if line[x] != ".":
                parts.append(f'<path fill="{COLOURS[line[x]]}" d="M{x + left} {y + top}h{end - x}v1h-{end - x}z"/>')
            x = end
    return "".join(parts)


def whole(half):
    return [line + line[::-1] for line in half]


def save(name, label, body, moving=""):
    style = ""
    if moving:
        style = (f"<style>.m{{animation:m {moving} steps(1) infinite}}@keyframes m{{50%{{transform:translateY(1px)}}}}"
                 "@media(prefers-reduced-motion:reduce){.m{animation:none}}</style>")
    (Path(__file__).parent / "tiles" / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="64" height="64" '
        f'shape-rendering="crispEdges" role="img" aria-label="{label}">{style}{body}</svg>\n', encoding="utf-8")


def main():
    floor = pixels(FLOOR)
    save("floor", "floor", floor)
    save("wall", "wall", pixels(WALL))
    save("torch", "a torch on the wall", pixels(WALL) + pixels(["bb"] * 5, 7, 8)
         + f'<g class="m">{pixels(TORCH, 2, 2)}</g>', "0.5s")
    save("open-door", "an open door", floor + pixels(["4" * 16] + ["4k" + "." * 12 + "k4"] * 14 + ["3" * 16]))
    save("door", "a locked door", pixels(whole(HALVES["door"])))
    sword = "".join(f'<path fill="{COLOURS[c]}" d="M{x} {y}h1v1h-1z"/>' for x, y, c in SWORD)
    save("hero", "the hero", floor + f'<g class="m">{pixels(whole(HALVES["hero"]))}{sword}</g>', "1.2s")
    for name, speed in (("blackout", "1.6s"), ("customer", "0.7s"), ("dust", "1.3s"), ("overtime", "1s"),
                        ("boss", "1.5s"), ("coin", "1.1s")):
        save(name, name, floor + f'<g class="m">{pixels(whole(HALVES[name]))}</g>', speed)
    save("chest", "an open chest", floor + pixels(whole(HALVES["chest"])))
    table = '<path fill="#6b4630" d="M0 0h16v16H0z"/><path fill="#553622" d="M0 15h16v1H0zM15 0h1v16h-1z"/>'
    save("hole", "empty", table + '<circle cx="7.5" cy="7.5" r="6" fill="#2b1b12" shape-rendering="auto"/>')
    for name in ("goblin-coin", "your-coin"):
        save(name, name, table + f'<g transform="translate(-.5 0)">{pixels(whole(HALVES[name]))}</g>')


if __name__ == "__main__":
    main()
