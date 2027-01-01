"""Four in a row against a goblin. Nothing in here knows about GitHub."""

ROWS, COLUMNS = 6, 7
HERO, GOBLIN, EMPTY = "h", "g", "."


class NotAllowed(Exception):
    """The move makes no sense right now. The text tells the player why."""


def new_four():
    return {"board": [EMPTY * COLUMNS] * ROWS, "result": "", "heroes": 0, "goblin": 0, "draws": 0}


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
    """How good this looks for the goblin: open lines with more of its coins are better."""
    points = 0
    for line in LINES:
        coins = [board[r][c] for r, c in line]
        mine, theirs = coins.count(GOBLIN), coins.count(HERO)
        if not theirs:
            points += mine ** 2
        if not mine:
            points -= theirs ** 2
    return points


def look_ahead(board, moves, goblins_turn, low=-10**6, high=10**6):
    """The best value the goblin can reach if both sides play well for this many moves (minimax)."""
    won = winner(board)
    if won:
        return (10**5 + moves) * (1 if won == GOBLIN else -1)  # win early, lose late
    if is_full(board) or moves == 0:
        return 0 if is_full(board) else value(board)
    best = -10**6 if goblins_turn else 10**6
    for column in sorted(range(COLUMNS), key=lambda c: abs(c - COLUMNS // 2)):
        after = drop(board, column, GOBLIN if goblins_turn else HERO)
        if after is None:
            continue
        result = look_ahead(after, moves - 1, not goblins_turn, low, high)
        if goblins_turn:
            best = max(best, result)
            low = max(low, best)
        else:
            best = min(best, result)
            high = min(high, best)
        if low >= high:
            break  # the other side would never let it come to this
    return best


def goblins_choice(board, moves=3):
    """Looks only a few moves ahead, so that it can be beaten."""
    possible = [c for c in range(COLUMNS) if board[0][c] == EMPTY]
    return max(possible, key=lambda c: (look_ahead(drop(board, c, GOBLIN), moves, False), -abs(c - COLUMNS // 2)))


def drop_coin(four, column):
    if four["result"]:  # the last game is over, so this coin starts a new one
        four.update(board=[EMPTY * COLUMNS] * ROWS, result="")
    board = drop(four["board"], column, HERO)
    if board is None:
        raise NotAllowed("That column is full. Please take another one.")
    answer = ""
    if not winner(board) and not is_full(board):
        reply = goblins_choice(board)
        board = drop(board, reply, GOBLIN)
        answer = f"The goblin answered in column {reply + 1}. Your turn again, or anybody else's."
    four["board"] = board
    won = winner(board)
    if won == HERO:
        four["heroes"] += 1
        four["result"] = answer = "The heroes won this round. Well done! The next coin starts a new game."
    elif won == GOBLIN:
        four["goblin"] += 1
        four["result"] = answer = "The goblin won this round. The next coin starts a new game."
    elif is_full(board):
        four["draws"] += 1
        four["result"] = answer = "A draw. The next coin starts a new game."
    return answer
