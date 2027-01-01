"""Four in a row against a small bot. Nothing in here knows about GitHub."""

ROWS, COLUMNS = 6, 7
VISITOR, BOT, EMPTY = "v", "b", "."


class NotAllowed(Exception):
    """The move makes no sense right now. The text tells the player why."""


def new_four():
    return {"board": [EMPTY * COLUMNS] * ROWS, "result": "", "visitors": 0, "bot": 0, "draws": 0}


LINES = [[(r + k * down, c + k * right) for k in range(4)]
         for r in range(ROWS) for c in range(COLUMNS) for down, right in ((0, 1), (1, 0), (1, 1), (1, -1))
         if r + 3 * down < ROWS and 0 <= c + 3 * right < COLUMNS]


def drop(board, column, who):
    """The board after this disc, or None if the column is full."""
    for r in reversed(range(ROWS)):
        if board[r][column] == EMPTY:
            return board[:r] + [board[r][:column] + who + board[r][column + 1:]] + board[r + 1:]
    return None


def winner(board):
    for line in LINES:
        discs = {board[r][c] for r, c in line}
        if len(discs) == 1 and discs != {EMPTY}:
            return discs.pop()
    return None


def is_full(board):
    return EMPTY not in board[0]


def value(board):
    """How good this looks for the bot: open lines with more of its discs are better."""
    points = 0
    for line in LINES:
        discs = [board[r][c] for r, c in line]
        mine, theirs = discs.count(BOT), discs.count(VISITOR)
        if not theirs:
            points += mine ** 2
        if not mine:
            points -= theirs ** 2
    return points


def look_ahead(board, moves, bots_turn, low=-10**6, high=10**6):
    """The best value the bot can reach if both sides play well for this many moves (minimax)."""
    won = winner(board)
    if won:
        return (10**5 + moves) * (1 if won == BOT else -1)  # win early, lose late
    if is_full(board) or moves == 0:
        return 0 if is_full(board) else value(board)
    best = -10**6 if bots_turn else 10**6
    for column in sorted(range(COLUMNS), key=lambda c: abs(c - COLUMNS // 2)):
        after = drop(board, column, BOT if bots_turn else VISITOR)
        if after is None:
            continue
        result = look_ahead(after, moves - 1, not bots_turn, low, high)
        if bots_turn:
            best = max(best, result)
            low = max(low, best)
        else:
            best = min(best, result)
            high = min(high, best)
        if low >= high:
            break  # the other side would never let it come to this
    return best


def bots_choice(board, moves=3):
    """Looks only a few moves ahead, so that it can be beaten."""
    possible = [c for c in range(COLUMNS) if board[0][c] == EMPTY]
    return max(possible, key=lambda c: (look_ahead(drop(board, c, BOT), moves, False), -abs(c - COLUMNS // 2)))


def drop_disc(four, column):
    if four["result"]:  # the last game is over, so this disc starts a new one
        four.update(board=[EMPTY * COLUMNS] * ROWS, result="")
    board = drop(four["board"], column, VISITOR)
    if board is None:
        raise NotAllowed("That column is full. Please take another one.")
    answer = ""
    if not winner(board) and not is_full(board):
        reply = bots_choice(board)
        board = drop(board, reply, BOT)
        answer = f"The bot answered in column {reply + 1}. Your turn again, or anybody else's."
    four["board"] = board
    won = winner(board)
    if won == VISITOR:
        four["visitors"] += 1
        four["result"] = answer = "The visitors won this round. Well done! The next disc starts a new game."
    elif won == BOT:
        four["bot"] += 1
        four["result"] = answer = "The bot won this round. The next disc starts a new game."
    elif is_full(board):
        four["draws"] += 1
        four["result"] = answer = "A draw. The next disc starts a new game."
    return answer
