#!/usr/bin/env python3
"""A simple text-based checkers game for two human players.

Only simple diagonal moves are supported; captures, jumps, kings, and
mandatory-capture rules are intentionally omitted (see README.md).
"""

from __future__ import annotations

BOARD_SIZE = 8


def init_board() -> list[list[str]]:
    """Return an empty BOARD_SIZE x BOARD_SIZE board (list of rows)."""
    return [['.' for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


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
                if i < 3:
                    board[i][j] = 'b'
                elif i > 4:
                    board[i][j] = 'r'
    return board


def parse_square(square: object) -> tuple[int, int] | None:
    """
    Parse a single square string like 'b6' or 'a1' into (row, col) indices.

    Convention: rank 8 is the top row (index 0), rank 1 is the bottom row (index 7).
    File letter a-h maps to column 0..7 from left to right.
    Whitespace is stripped and letters are case-insensitive.
    Returns (row, col) or None if the square is malformed/invalid.
    """
    if not isinstance(square, str):
        return None
    square = square.strip().lower()
    if len(square) != 2:
        return None
    file_char, rank_char = square[0], square[1]
    if not ('a' <= file_char <= 'h'):
        return None
    if not ('1' <= rank_char <= '8'):
        return None
    row = 8 - int(rank_char)  # invert rank: 8 -> 0, 1 -> 7
    col = ord(file_char) - ord('a')
    return row, col


def print_board(board: list[list[str]]) -> None:
    """Print the current board in the classic layout."""
    print("  a b c d e f g h")
    for i, row in enumerate(board):
        print(f"{8 - i} " + " ".join(row) + f" {8 - i}")


def try_move(
    board: list[list[str]], src: str, dst: str, player: str
) -> bool:
    """
    Validate and apply a *simple* diagonal move from src to dst.

    Rules (simple moves only):
      - src and dst must be well-formed squares (file a-h + rank 1-8).
      - src must contain a piece belonging to `player`.
      - dst must be empty and diagonally adjacent (|Δrow|, |Δcol| == 1).
    Pieces may move in any of the four diagonal directions (forward and
    backward are both allowed). Captures are not supported.
    Return True if the move was applied, False otherwise.
    """
    src_info = parse_square(src)
    dst_info = parse_square(dst)
    if src_info is None or dst_info is None:
        print("Invalid square: use a file letter (a-h) and a rank (1-8).")
        return False
    sr, sc = src_info
    dr, dc = dst_info
    piece = board[sr][sc]
    if piece == '.':
        print(f"No piece at source {src}.")
        return False
    if piece != player:
        print(f"You may only move your own pieces ({player}).")
        return False
    if board[dr][dc] != '.':
        print(f"Destination {dst} is occupied.")
        return False
    if abs(sr - dr) != 1 or abs(sc - dc) != 1:
        print(f"Move must be exactly one square diagonally.")
        return False
    board[dr][dc] = piece
    board[sr][sc] = '.'
    return True


def main():
    """Run the interactive checkers game.

    Black ('b') starts on the dark squares (row+col odd) of rows 0-2 (ranks 8-6);
    red ('r') starts on the same dark squares of rows 5-7 (ranks 3-1).
    Players alternate turns; enter moves as 'src-dst' (e.g., 'b6-a5').
    Type 'quit', 'q', or 'exit' to leave the game.
    """
    board = starting_board()

    player = 'b'
    while True:
        print_board(board)
        try:
            prompt = input(f"Player {player} move (e.g., b6-a5): ").strip()
        except EOFError:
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
        result = try_move(board, src_str, dst_str, player)
        if result:
            player = 'r' if player == 'b' else 'b'


if __name__ == "__main__":
    main()
