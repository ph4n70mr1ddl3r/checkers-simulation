#!/usr/bin/env python3

BOARD_SIZE = 8


def init_board():
    """Return an empty 8x8 board (list of rows)."""
    return [['.' for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


def starting_board():
    """Return a board with the standard starting position.

    Black ('b') occupies rows 0-2 (ranks 8-6) in odd columns;
    red ('r') occupies rows 5-7 (ranks 1-3) in odd columns.
    Rows 3-4 are empty.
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


def parse_square(square):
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


def print_board(board):
    """Print the current board in the classic layout."""
    print("  a b c d e f g h")
    for i, row in enumerate(board):
        print(f"{8 - i} " + " ".join(row) + f" {8 - i}")


def try_move(board, src, dst, player):
    """
    Validate and apply a *simple* diagonal move from src to dst.

    Rules (simple moves only):
      - src and dst must be well-formed squares.
      - src must contain a piece belonging to `player`.
      - dst must be empty and diagonally adjacent (|Δrow|, |Δcol| == 1).
    Return True if the move was applied, False otherwise.
    """
    src_info = parse_square(src)
    dst_info = parse_square(dst)
    if src_info is None or dst_info is None:
        print("Invalid move format, please use 'src-dst' (e.g., b6-a5).")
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

    Black ('b') starts on rows 0-2 odd columns, red ('r') on rows 5-7 odd columns.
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
            print("Invalid move format, try again (e.g., b6-a5).")
            continue
        src_str, dst_str = parts[0], parts[1]
        result = try_move(board, src_str, dst_str, player)
        if result:
            player = 'r' if player == 'b' else 'b'


if __name__ == "__main__":
    main()
