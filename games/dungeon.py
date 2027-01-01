"""The dungeon: one hero, shared by all visitors. Nothing in here knows about GitHub."""

import random
from collections import deque

from four import NotAllowed

# 1 to 4 and F are monsters, D is the door to F, g is gold, H is where the hero starts.
MAP = ["#############",
       "#1..#.F.#..2#",
       "#...#...#...#",
       "#.g.#g.g#.g.#",
       "##.###D###.##",
       "#..g.....g..#",
       "#3....H....4#",
       "#############"]
MONSTERS = {
    "1": {"name": "Blackout", "tile": "blackout", "life": 10},
    "2": {"name": "The Angry Customer", "tile": "customer", "life": 10},
    "3": {"name": "The Dust Blob", "tile": "dust", "life": 10},
    "4": {"name": "Overtime", "tile": "overtime", "life": 10},
    "F": {"name": "The Internship Dragon", "tile": "boss", "life": 20},
}
XP_PER_LEVEL = 20


def find(letter):
    return [(r, c) for r, line in enumerate(MAP) for c, here in enumerate(line) if here == letter]


PLACE = {letter: find(letter)[0] for letter in MONSTERS}
DOOR = find("D")[0]


def new_floor(number=1):
    return {"floor": number, "hero": list(find("H")[0]), "gold_left": [list(g) for g in find("g")],
            "life": {letter: monster["life"] for letter, monster in MONSTERS.items()}}


def new_dungeon():
    return {**new_floor(), "xp": 0, "gold": 0, "heroes": {}, "log": []}


def name_of(place):
    """(6, 5) is called F7, like on a chess board."""
    return f"{'ABCDEFGHIJKLM'[place[1]]}{place[0] + 1}"


def place_of(name):
    return int(name[1:]) - 1, "ABCDEFGHIJKLM".index(name[0])


def door_is_open(dungeon):
    return all(dungeon["life"][letter] == 0 for letter in "1234")


def is_won(dungeon):
    return dungeon["life"]["F"] == 0


def monster_at(place):
    return next((letter for letter in MONSTERS if PLACE[letter] == tuple(place)), None)


def can_walk(dungeon, place):
    r, c = place
    if MAP[r][c] == "#" or monster_at(place):
        return False
    return tuple(place) != DOOR or door_is_open(dungeon)


def neighbours(place):
    r, c = place
    return [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]


def all_ways(dungeon):
    """The shortest way from the hero to every tile he can reach, found step by step outwards."""
    start = tuple(dungeon["hero"])
    ways, waiting = {start: [start]}, deque([start])
    while waiting:
        here = waiting.popleft()
        for there in neighbours(here):
            if there not in ways and can_walk(dungeon, there):
                ways[there] = ways[here] + [there]
                waiting.append(there)
    return ways


def go(dungeon, target, player, dice=random):
    """Walk to a tile. If a monster stands there, walk next to it and hit it."""
    if is_won(dungeon):
        dungeon.update(new_floor(dungeon["floor"] + 1))
        return tell(dungeon, player, "opened floor", dungeon["floor"], "The monsters are back!")
    ways, letter = all_ways(dungeon), monster_at(target)
    if letter and dungeon["life"][letter] == 0:
        raise NotAllowed("That monster is beaten already.")
    if target == DOOR and not door_is_open(dungeon):
        raise NotAllowed("The door is locked. Beat the four monsters first.")
    goals = [n for n in neighbours(target) if n in ways] if letter else [target] if target in ways else []
    if not goals:
        raise NotAllowed("The hero can't get there.")
    way = min((ways[g] for g in goals), key=len)
    dungeon["hero"] = list(way[-1])
    gold = [g for g in dungeon["gold_left"] if tuple(g) in way]
    dungeon["gold_left"] = [g for g in dungeon["gold_left"] if g not in gold]
    dungeon["gold"] += len(gold)
    found = f"and found {len(gold)} gold" if gold else ""
    if not letter:
        if len(way) == 1:
            raise NotAllowed("The hero is standing there already.")
        reward(dungeon, player, len(gold))
        return tell(dungeon, player, f"walked to {name_of(target)}", found)
    hit, monster = dice.randint(1, 6), MONSTERS[letter]
    dungeon["life"][letter] = max(0, dungeon["life"][letter] - hit)
    reward(dungeon, player, hit + len(gold))
    if dungeon["life"][letter]:
        return tell(dungeon, player, f"hit {monster['name']} for {hit}", found)
    opened = "The door to the dragon is open!" if letter != "F" and door_is_open(dungeon) else ""
    return tell(dungeon, player, f"defeated {monster['name']}", found, opened)


def reward(dungeon, player, xp):
    dungeon["xp"] += xp
    dungeon["heroes"][player] = dungeon["heroes"].get(player, 0) + xp


def tell(dungeon, player, what, *more):
    words = [str(m) for m in more if m != ""]
    sentence = " ".join([what] + [w for w in words if not w.endswith("!")]) + "."
    sentence += "".join(" " + w for w in words if w.endswith("!"))
    dungeon["log"] = ([{"name": player, "what": sentence}] + dungeon["log"])[:3]
    return f"You {sentence}"
