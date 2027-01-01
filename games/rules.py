"""The rules of the three games. Nothing in here knows about GitHub, so it is easy to test."""

import re
from pathlib import Path

STORY = (Path(__file__).parent / "story.txt").read_text(encoding="utf-8").split()
WORDS_PER_PULL = 6

LAMP_ROWS, LAMP_COLUMNS = "ABCDEF", 10
ROWS, COLUMNS = 6, 7
VISITOR, CHIP, EMPTY = "v", "c", "."

MOVE = re.compile(r"play: (?:plug ([123])|lamp ([A-F])(10|[1-9])|drop ([1-7]))")


class NotAllowed(Exception):
    """The move makes no sense right now. The text tells the player why."""


def new_state():
    return {
        # sockets: who sits where, from left to right. 0 is the spare.
        "plug": {"sockets": [1, 2, 3, 0], "words": WORDS_PER_PULL, "marks": [], "pulls": 0, "stories": 0},
        "lamps": [".#..#.###.", ".#..#..#..", ".####..#..", ".#..#..#..", ".#..#..#..", ".#..#.###."],
        "four": {"board": [EMPTY * COLUMNS] * ROWS, "result": "", "visitors": 0, "chip": 0, "draws": 0},
        "players": [],
    }


def play(state, title, player):
    """Do the move in the title of an issue. Returns what we tell the player."""
    move = MOVE.fullmatch(title.strip())
    if not move:
        raise NotAllowed("I don't know that move. Please use the pictures on my profile.")
    worker, row, lamp, column = move.groups()
    if worker:
        name, answer = f"pulled plug {worker}", pull_plug(state["plug"], int(worker))
    elif row:
        name, answer = f"switched lamp {row}{lamp}", switch_lamp(state["lamps"], row, int(lamp))
    else:
        name, answer = f"dropped a coin in column {column}", drop_coin(state["four"], int(column) - 1)
    state["players"] = ([{"name": player, "move": name}] + state["players"])[:5]
    return answer


# ---- Pull the plug

def pull_plug(plug, worker):
    """The worker dies, the spare does its job, and the dead one comes back as the new spare."""
    sockets = plug["sockets"]
    dead, spare = sockets.index(worker), sockets.index(0)
    sockets[dead], sockets[spare] = 0, worker
    plug["pulls"] += 1
    if plug["words"] >= len(STORY):  # the last visitor finished it, so begin again
        plug.update(words=0, marks=[])
        plug["stories"] += 1
    elif plug["words"]:
        plug["marks"].append(plug["words"])
    plug["words"] = min(plug["words"] + WORDS_PER_PULL, len(STORY))
    return f"You unplugged worker {worker}. The spare took over, and the story went on without losing a word."


# ---- The lamps

def switch_lamp(lamps, row, number):
    if not 1 <= number <= LAMP_COLUMNS:
        raise NotAllowed("There is no such lamp.")
    line, n = list(lamps[LAMP_ROWS.index(row)]), number - 1
    line[n] = "." if line[n] == "#" else "#"
    lamps[LAMP_ROWS.index(row)] = "".join(line)
    return f"Lamp {row}{number} is {'on' if line[n] == '#' else 'off'} now."


# ---- Four in a row

LINES = [[(r + k * down, c + k * right) for k in range(4)]
         for r in range(ROWS) for c in range(COLUMNS) for down, right in ((0, 1), (1, 0), (1, 1), (1, -1))
         if r + 3 * down < ROWS and 0 <= c + 3 * right < COLUMNS]


def drop(board, column, who):
    """The board after this coin, or None if the column is full."""
    for r in reversed(range(ROWS)):
        if board[r][column] == EMPTY:
            return board[:r] + [board[r][:column] + who + board[r][column + 1:]] + board[r + 1:]
    return None


def winner(board):
    for line in LINES:
        coins = {board[r][c] for r, c in line}
        if len(coins) == 1 and coins != {EMPTY}:
            return coins.pop()
    return None


def is_full(board):
    return EMPTY not in board[0]


def value(board):
    """How good this looks for the chip: open lines with more of its coins are better."""
    points = 0
    for line in LINES:
        coins = [board[r][c] for r, c in line]
        mine, theirs = coins.count(CHIP), coins.count(VISITOR)
        if not theirs:
            points += mine ** 2
        if not mine:
            points -= theirs ** 2
    return points


def look_ahead(board, moves, chips_turn, low=-10**6, high=10**6):
    """The best value the chip can reach if both sides play well for this many moves (minimax)."""
    won = winner(board)
    if won:
        return (10**5 + moves) * (1 if won == CHIP else -1)  # win early, lose late
    if is_full(board) or moves == 0:
        return 0 if is_full(board) else value(board)
    best = -10**6 if chips_turn else 10**6
    for column in sorted(range(COLUMNS), key=lambda c: abs(c - COLUMNS // 2)):
        after = drop(board, column, CHIP if chips_turn else VISITOR)
        if after is None:
            continue
        result = look_ahead(after, moves - 1, not chips_turn, low, high)
        if chips_turn:
            best = max(best, result)
            low = max(low, best)
        else:
            best = min(best, result)
            high = min(high, best)
        if low >= high:
            break  # the other side would never let it come to this
    return best


def chips_choice(board, moves=3):
    """Looks only a few moves ahead, so that it can be beaten."""
    possible = [c for c in range(COLUMNS) if board[0][c] == EMPTY]
    return max(possible, key=lambda c: (look_ahead(drop(board, c, CHIP), moves, False), -abs(c - COLUMNS // 2)))


def drop_coin(four, column):
    if four["result"]:  # the last game is over, so this coin starts a new one
        four.update(board=[EMPTY * COLUMNS] * ROWS, result="")
    board = drop(four["board"], column, VISITOR)
    if board is None:
        raise NotAllowed("That column is full. Please take another one.")
    answer = ""
    if not winner(board) and not is_full(board):
        reply = chips_choice(board)
        board = drop(board, reply, CHIP)
        answer = f"The chip answered in column {reply + 1}. Your turn again, or anybody else's."
    four["board"] = board
    won = winner(board)
    if won == VISITOR:
        four["visitors"] += 1
        four["result"] = answer = "Visitors won this round. Well done! The next coin starts a new game."
    elif won == CHIP:
        four["chip"] += 1
        four["result"] = answer = "The chip won this round. The next coin starts a new game."
    elif is_full(board):
        four["draws"] += 1
        four["result"] = answer = "A draw. The next coin starts a new game."
    return answer
