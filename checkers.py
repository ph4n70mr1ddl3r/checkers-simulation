#!/usr/bin/env python3
"""A simple text-based checkers game for two human players.

Only simple diagonal moves are supported; captures, jumps, kings, and
mandatory-capture rules are intentionally omitted (see README.md).
"""

from __future__ import annotations

__version__ = "1.0.0"

BOARD_SIZE = 8
EMPTY = '.'
BLACK = 'b'
RED = 'r'
MIN_RANK = 1
MAX_RANK = BOARD_SIZE
MAX_FILE = chr(ord('a') + BOARD_SIZE - 1)
# Coordinate convention: row 0 is rank 8 (top), row 7 is rank 1 (bottom).
# Column 0 is file 'a', column BOARD_SIZE-1 is file 'h'.
HOME_ROWS = BOARD_SIZE // 2 - 1  # home rows per side: black rows 0-2, red rows 5-7
# Board column labels, matching MAX_FILE.
_COLUMNS = [chr(ord('a') + col) for col in range(BOARD_SIZE)]
# ASCII digits only; `str.isdigit()` would also accept Unicode digits like '①'.
_DIGITS = frozenset("0123456789")

__all__ = [
    "BLACK",
    "BOARD_SIZE",
    "EMPTY",
    "HOME_ROWS",
    "MAX_FILE",
    "MAX_RANK",
    "MIN_RANK",
    "RED",
    "__version__",
    "init_board",
    "is_diagonal_adjacent",
    "main",
    "parse_square",
    "print_board",
    "starting_board",
    "try_move",
]


def is_diagonal_adjacent(sr: int, sc: int, dr: int, dc: int) -> bool:
    """Return True if (sr, sc) and (dr, dc) are exactly one diagonal step apart."""
    return abs(sr - dr) == 1 and abs(sc - dc) == 1


def init_board() -> list[list[str]]:
    """Return an empty BOARD_SIZE x BOARD_SIZE board (list of rows)."""
    return [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


def starting_board() -> list[list[str]]:
    """Return a board with the standard starting position.

    Pieces occupy the dark squares (where (row + col) is odd) in the top
    three rows for black ('b', rows 0-2, ranks 8-6) and bottom three rows
    for red ('r', rows 5-7, ranks 3-1). Rows 3-4 (ranks 5-4) are empty.
    Total of 12 black + 12 red pieces = 24 pieces on the board.
    """
    board = init_board()
    for i in range(BOARD_SIZE):
        for j in range(BOARD_SIZE):
            if (i + j) % 2 == 1:
                if i < HOME_ROWS:
                    board[i][j] = BLACK
                elif i >= BOARD_SIZE - HOME_ROWS:
                    board[i][j] = RED
    return board


def parse_square(square: object) -> tuple[int, int] | None:
    """Parse a square string like 'b6' or 'a1' into (row, col) indices.

    Convention: rank 8 is the top row (index 0), rank 1 is the bottom row
    (index 7). File letters a-h map to columns 0-7 from left to right.
    Whitespace is stripped and letters are case-insensitive. Returns
    (row, col) or None if the square is malformed/invalid.
    """
    if not isinstance(square, str):
        return None
    square = square.strip().lower()
    if len(square) < 2:
        return None
    file_char, rank_str = square[0], square[1:]
    if not ('a' <= file_char <= MAX_FILE):
        return None
    if not all(ch in _DIGITS for ch in rank_str):
        return None
    if len(rank_str) > 1 and rank_str[0] == '0':
        # Reject leading zeros such as '06' or '08'; ranks are 1-8.
        return None
    rank = int(rank_str)
    if not (MIN_RANK <= rank <= MAX_RANK):
        return None
    # Invert rank: rank 8 is row 0 (top), rank 1 is row 7 (bottom).
    row = BOARD_SIZE - rank
    col = ord(file_char) - ord('a')
    return row, col


def print_board(board: list[list[str]]) -> None:
    """Print the current board in the classic layout."""
    header = "  " + " ".join(_COLUMNS)
    print(header)
    for i, row in enumerate(board):
        rank = BOARD_SIZE - i
        print(f"{rank} " + " ".join(row) + f" {rank}")


def try_move(board: list[list[str]], src: str, dst: str, player: str) -> tuple[bool, str]:
    """Validate and apply a *simple* diagonal move from src to dst.

    Rules (simple moves only):
      - src and dst must be well-formed squares (file a-h + rank 1-8).
      - src must contain a piece belonging to `player`.
      - dst must be empty and diagonally adjacent (|Δrow|, |Δcol| == 1).
    Pieces may move in any of the four diagonal directions (forward and
    backward are both allowed). Captures are not supported.

    On failure, returns (False, reason) and leaves the board unchanged.
    Returns (True, "") if the move was applied.
    """
    src_info = parse_square(src)
    dst_info = parse_square(dst)
    if player not in (BLACK, RED):
        return False, f"Invalid player: {player!r}."
    if src_info is None:
        return False, f"Invalid square: source {src!r}."
    if dst_info is None:
        return False, f"Invalid square: destination {dst!r}."
    sr, sc = src_info
    dr, dc = dst_info
    piece = board[sr][sc]
    if piece == EMPTY:
        return False, f"No piece at source {src}."
    if piece != player:
        return False, f"You may only move your own pieces ({player})."
    if not is_diagonal_adjacent(sr, sc, dr, dc):
        return False, "Move must be exactly one square diagonally."
    if board[dr][dc] != EMPTY:
        return False, f"Destination {dst} is occupied by {board[dr][dc]!r}."
    board[dr][dc] = piece
    board[sr][sc] = EMPTY
    return True, ""


def main() -> None:
    """Run the interactive checkers game.

    Black ('b') starts on the dark squares (row+col odd) of rows 0-2 (ranks 8-6);
    red ('r') starts on the same dark squares of rows 5-7 (ranks 3-1).
    Players alternate turns; Black first. On your turn enter a move as 'src-dst'
    (e.g., 'b6-a5'). The turn passes to the opponent only when a move succeeds;
    invalid input keeps the current player's turn.
    Type 'quit', 'q', or 'exit' to leave the game.
    """
    board = starting_board()

    player = BLACK
    while True:
        print_board(board)
        try:
            prompt = input(f"Player {player} move (e.g., b6-a5): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("Goodbye!")
            break
        if not prompt:
            continue
        if prompt.lower() in ('quit', 'q', 'exit'):
            print("Goodbye!")
            break
        parts = [p.strip() for p in prompt.split('-')]
        if len(parts) != 2:
            print("Invalid format: use 'src-dst' (e.g., b6-a5).")
            continue
        src_str, dst_str = parts[0], parts[1]
        result, message = try_move(board, src_str, dst_str, player)
        if result:
            player = RED if player == BLACK else BLACK
        else:
            print(message)


if __name__ == "__main__":
    main()
