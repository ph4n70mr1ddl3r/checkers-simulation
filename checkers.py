#!/usr/bin/env python3
"""A simple text-based checkers game for two human players.

Only simple diagonal moves are supported; captures, jumps, kings, promotion,
and mandatory-capture rules are intentionally omitted (see README.md).
"""

from __future__ import annotations

from typing import Optional

__version__ = "1.1.0"

BOARD_SIZE = 8
EMPTY = '.'
BLACK = 'b'
RED = 'r'
MIN_RANK = 1
MAX_RANK = BOARD_SIZE
MIN_FILE = 'a'
MAX_FILE = chr(ord(MIN_FILE) + BOARD_SIZE - 1)
# Coordinate convention: row 0 is rank MAX_RANK (top) and row BOARD_SIZE-1 is
# rank MIN_RANK (bottom); column 0 is file MIN_FILE and column BOARD_SIZE-1 is
# file MAX_FILE. On 8x8: rows 0-7 map to ranks 8-1, columns 0-7 to files a-h.
# Rows per side (3 on 8x8), leaving BOARD_SIZE - 2*HOME_ROWS (2) empty
# middle rows: black occupies rows 0 to HOME_ROWS-1 and red occupies rows
# BOARD_SIZE-HOME_ROWS to BOARD_SIZE-1.
HOME_ROWS = (BOARD_SIZE - 2) // 2
# Board column labels, from MIN_FILE through MAX_FILE.
_COLUMNS = [chr(ord(MIN_FILE) + col) for col in range(BOARD_SIZE)]
# Legal opening move for each color, used as the interactive prompt example.
_EXAMPLE_MOVES = {BLACK: "b6-a5", RED: "a3-b4"}
# Quit commands accepted by main(), matched case-insensitively.
_QUIT_COMMANDS = frozenset(("quit", "q", "exit"))
# ASCII digits only; `str.isdigit()` would also accept Unicode digits like '①'.
_DIGITS = frozenset("0123456789")
# Shared invalid-board message for print_board and try_move.
_INVALID_BOARD_MESSAGE = (
    f"Invalid board: must be a list of {BOARD_SIZE} rows, each row a list of "
    f"{BOARD_SIZE} cells, with every cell one of EMPTY ({EMPTY!r}), "
    f"BLACK ({BLACK!r}), or RED ({RED!r})."
)
# Shared invalid-player guidance for try_move.
_PLAYER_HINT = f"expected BLACK ({BLACK!r}) or RED ({RED!r})"
# Shared invalid-square guidance for try_move.
_SQUARE_HINT = (
    f"expected two adjacent characters: one file letter {MIN_FILE}-{MAX_FILE} "
    f"and one ASCII rank digit {MIN_RANK}-{MAX_RANK}"
)

__all__ = [
    "BLACK",
    "BOARD_SIZE",
    "EMPTY",
    "HOME_ROWS",
    "MAX_FILE",
    "MAX_RANK",
    "MIN_FILE",
    "MIN_RANK",
    "RED",
    "__version__",
    "format_board",
    "has_any_move",
    "init_board",
    "is_diagonal_adjacent",
    "legal_moves",
    "main",
    "parse_square",
    "print_board",
    "starting_board",
    "try_move",
]


def _base_str(value: str) -> str:
    """Return value's underlying str content, ignoring str subclass overrides.

    Used to safely extract the plain string from str subclasses (e.g. test
    fixtures that override .strip()/ .lower()) so that downstream validation
    logic always operates on canonical values.
    """
    return str.__str__(value)


def _square_name(row: int, col: int) -> str:
    """Return the square name (e.g. 'b6') for 0-based (row, col) indices.

    Inverse of parse_square: row 0 is rank MAX_RANK (top) and column 0 is
    file MIN_FILE (left), so (0, 1) -> 'b8' and (BOARD_SIZE - 1, 0) -> 'a1'.
    """
    return f"{chr(ord(MIN_FILE) + col)}{MAX_RANK - row}"


def _is_valid_board(board: object) -> bool:
    """Return True if board is a list of BOARD_SIZE rows, each a list of
    BOARD_SIZE cells.

    Each cell must be one of EMPTY, BLACK, or RED.
    """
    if not (
        isinstance(board, list)
        and len(board) == BOARD_SIZE
        and all(isinstance(row, list) and len(row) == BOARD_SIZE for row in board)
    ):
        return False
    # Reject aliased row objects: each row must be an independent list so a
    # move only affects the intended row.
    if len({id(row) for row in board}) != BOARD_SIZE:
        return False
    return all(
        isinstance(cell, str) and _base_str(cell) in (EMPTY, BLACK, RED)
        for row in board
        for cell in row
    )


def is_diagonal_adjacent(
    src_row: int, src_col: int, dst_row: int, dst_col: int
) -> bool:
    """Return True if (src_row, src_col) and (dst_row, dst_col) are exactly one square apart diagonally."""

    return abs(src_row - dst_row) == 1 and abs(src_col - dst_col) == 1


def init_board() -> list[list[str]]:
    """Return an empty BOARD_SIZE x BOARD_SIZE board (list of rows)."""
    return [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


def starting_board() -> list[list[str]]:
    """Return a board with the standard starting position.

    The board is 8×8 with columns a–h (left to right) and ranks 1–8 (bottom
    to top). Pieces occupy the dark squares (where row+col is odd) in the top
    three rows for black ('b', rows 0–2, ranks 8–6) and bottom three rows
    for red ('r', rows 5–7, ranks 3–1). Rows 3–4 (ranks 5–4) are empty.
    Total of 12 black + 12 red pieces = 24 pieces on the board.

    Coordinate note: row 0 corresponds to rank 8 (top), row 7 corresponds to
    rank 1 (bottom). Column 0 corresponds to file 'a', column 7 to file 'h'.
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


def parse_square(square: object) -> Optional[tuple[int, int]]:
    """Parse a square string like 'b6' or 'a1' into (row, col) indices.

    Coordinate convention: rank 8 is the top row (index 0) and rank 1 is the
    bottom row (index 7); file letters a-h map to columns 0-7 from left to
    right. Surrounding whitespace is stripped and letters are case-insensitive.
    After stripping leading and trailing whitespace, a square must be exactly
    two adjacent characters: one file letter a-h and one ASCII rank digit 1-8.
    Internal whitespace (e.g. 'b 6') or multi-character ranks (e.g. '06',
    '10') are rejected.
    Returns (row, col) or None if the square is malformed or invalid;
    non-string inputs return None.
    """
    if not isinstance(square, str):
        return None
    square = _base_str(square).strip().lower()
    if len(square) != 2:
        # Squares are exactly one file letter plus one rank digit; reject
        # any other length before further parsing. This also avoids calling
        # int() on very long digit strings, which can raise ValueError under
        # Python's int-string conversion limit.
        return None
    file_char, rank_str = square
    if not (MIN_FILE <= file_char <= MAX_FILE):
        return None
    if rank_str not in _DIGITS:
        return None
    rank = int(rank_str)
    if not (MIN_RANK <= rank <= MAX_RANK):
        return None
    # Convert rank to row index: rank 8 is row 0 (top), rank 1 is row 7
    # (bottom).
    row = MAX_RANK - rank
    col = ord(file_char) - ord(MIN_FILE)
    return row, col


def format_board(board: object) -> str:
    """Return the board as a string with file labels at the top and rank labels on the left and right.

    Raises ValueError if board is not a list of BOARD_SIZE rows, each a list
    of BOARD_SIZE cells, with every cell one of EMPTY, BLACK, or RED.
    """
    if not _is_valid_board(board):
        raise ValueError(_INVALID_BOARD_MESSAGE)
    header = "  " + " ".join(_COLUMNS)
    lines = [header]
    for i, row in enumerate(board):
        rank = MAX_RANK - i
        lines.append(
            f"{rank} " + " ".join(_base_str(cell) for cell in row) + f" {rank}"
        )
    return "\n".join(lines)


def print_board(board: object) -> None:
    """Print the board with file labels at the top and rank labels on the left and right.

    Raises ValueError if board is not a list of BOARD_SIZE rows, each a list
    of BOARD_SIZE cells, with every cell one of EMPTY, BLACK, or RED.
    """
    print(format_board(board))


def try_move(
    board: object, src: object, dst: object, player: object
) -> tuple[bool, str]:
    """Validate and apply a *simple* diagonal move from src to dst.

    Rules (simple moves only):
      - board must be a list of BOARD_SIZE rows, each a list of BOARD_SIZE
        cells containing only EMPTY, BLACK, or RED.
      - player must be BLACK or RED (any other value, including non-strings,
        is rejected).
      - src and dst must be well-formed squares, each exactly two adjacent
        characters after trimming surrounding whitespace: one file letter
        a-h and one ASCII rank digit 1-8; letters are case-insensitive and
        non-string values are rejected as malformed.
      - src must contain a piece belonging to `player`.
      - dst must be diagonally adjacent (|Δrow| == |Δcol| == 1) and empty.
    Pieces may move in any of the four diagonal directions (forward and
    backward are both allowed). Captures are not supported.

    Checks run in the order listed above (board, player, source square,
    destination square, source piece, ownership, adjacency, then destination
    emptiness); the first failing check determines the returned reason.
    To enumerate all moves a player can make on a board, see legal_moves().
    On failure, returns (False, reason) and leaves the board unchanged.
    On success, mutates board in place and returns (True, "").
    """
    if not _is_valid_board(board):
        return False, _INVALID_BOARD_MESSAGE
    if not isinstance(player, str) or _base_str(player) not in (BLACK, RED):
        return False, f"Invalid player: {player!r} ({_PLAYER_HINT})."
    player = _base_str(player)
    src_info = parse_square(src)
    if src_info is None:
        return False, f"Invalid square: source {src!r} ({_SQUARE_HINT})."
    dst_info = parse_square(dst)
    if dst_info is None:
        return False, (
            f"Invalid square: destination {dst!r} ({_SQUARE_HINT})."
        )
    src_row, src_col = src_info
    dst_row, dst_col = dst_info
    piece = _base_str(board[src_row][src_col])
    if piece == EMPTY:
        return False, f"No piece at source {src!r}."
    if piece != player:
        return False, (
            f"You may only move your own pieces ({player}); "
            f"source {src!r} contains {piece!r}."
        )
    if not is_diagonal_adjacent(src_row, src_col, dst_row, dst_col):
        return False, "Move must be exactly one square diagonally."
    occupant = _base_str(board[dst_row][dst_col])
    if occupant != EMPTY:
        return False, f"Destination {dst!r} is occupied by {occupant!r}."
    board[dst_row][dst_col] = piece
    board[src_row][src_col] = EMPTY
    return True, ""


def _validated_player(board: object, player: object) -> str:
    """Shared gate for legal_moves()/has_any_move(): validate board and side.

    Raises ValueError with format_board()'s message for an invalid board and
    with try_move()'s message for a player other than BLACK or RED, and
    returns the player as its canonical str content (str subclasses pass by
    content, exactly like try_move).
    """
    if not _is_valid_board(board):
        raise ValueError(_INVALID_BOARD_MESSAGE)
    if not isinstance(player, str) or _base_str(player) not in (BLACK, RED):
        raise ValueError(f"Invalid player: {player!r} ({_PLAYER_HINT}).")
    return _base_str(player)


def has_any_move(board: object, player: object) -> bool:
    """Return True if `player` has at least one simple move on `board`.

    Early-exit equivalent of ``len(legal_moves(board, player)) > 0`` that
    stops at the first playable piece/destination instead of building the
    whole list — useful for cheap "can anything still happen?" checks.
    The board is not modified. Raises ValueError for an invalid board (the
    same message format_board() raises) or for a player other than BLACK or
    RED (mirroring try_move's rejection).
    """
    player = _validated_player(board, player)
    for src_row in range(BOARD_SIZE):
        for src_col in range(BOARD_SIZE):
            if _base_str(board[src_row][src_col]) != player:
                continue
            for d_row in (-1, 1):
                for d_col in (-1, 1):
                    dst_row = src_row + d_row
                    dst_col = src_col + d_col
                    if (
                        0 <= dst_row < BOARD_SIZE
                        and 0 <= dst_col < BOARD_SIZE
                        and _base_str(board[dst_row][dst_col]) == EMPTY
                    ):
                        return True
    return False


def legal_moves(board: object, player: object) -> list[str]:
    """Return every simple move `player` can make on `board`, as 'src-dst'
    strings in the format the interactive game parses (e.g. 'b6-a5').

    Exactly the moves try_move() accepts are listed: the source must hold a
    piece of `player` and the destination must be one diagonal step away and
    empty — so for every returned move ``m``, ``try_move(board, *m.split('-'),
    player)`` returns ``(True, '')`` on the same board, and no other simple
    move does. The board is not modified.

    The list is ordered deterministically: by source square in row-major
    board order (row 0 first, column 0 first within a row), then by
    destination square in the same order (up-left, up-right, down-left,
    down-right).

    Note: this ordering is consistent with the try_move() validation order
    and ensures deterministic move presentation to players.

    Raises ValueError for an invalid board (the same message format_board()
    raises) or for a player other than BLACK or RED (mirroring try_move's
    rejection — a move list is only defined for a valid side to move).
    Returns [] when the player has no legal move (the game itself does not
    treat this as a win; see README.md).
    """
    player = _validated_player(board, player)
    moves: list[str] = []
    for src_row in range(BOARD_SIZE):
        for src_col in range(BOARD_SIZE):
            if _base_str(board[src_row][src_col]) != player:
                continue
            src = _square_name(src_row, src_col)
            for d_row in (-1, 1):
                for d_col in (-1, 1):
                    dst_row = src_row + d_row
                    dst_col = src_col + d_col
                    if not (
                        0 <= dst_row < BOARD_SIZE and 0 <= dst_col < BOARD_SIZE
                    ):
                        continue
                    if _base_str(board[dst_row][dst_col]) != EMPTY:
                        continue
                    moves.append(f"{src}-{_square_name(dst_row, dst_col)}")
    return moves


def main() -> None:
    """Run the interactive checkers game.

    Black ('b') pieces start on the dark squares (row+col odd) of rows 0–2
    (ranks 8–6); red ('r') pieces start on those of rows 5–7 (ranks 3–1).
    Players alternate turns; Black first. The prompt names the side to move
    by its piece symbol ('b' or 'r') and shows an opening-move example for
    that side. Enter a move as 'src-dst' with exactly one ASCII hyphen '-'
    and both parts non-empty. Input is case-insensitive, surrounding
    whitespace is ignored for both moves and quit commands, and whitespace
    between each square and the hyphen in a move is also ignored (e.g.,
    'B6 - a5'). The board is printed before the first turn and after each
    successful move. The turn passes to the opponent only when a move
    succeeds; invalid input keeps the current player's turn. Blank (or
    whitespace-only) input is ignored and re-prompts without changing the
    turn. Type 'quit', 'q', or 'exit' (case-insensitive) to leave the game;
    EOF or Ctrl-C also exits.

    Coordinate convention: The board is 8×8 with columns a–h (left to right)
    and ranks 1–8 (bottom to top). Square 'a1' is the bottom-left corner,
    'h8' is the top-right corner. Moves use descriptive square names like
    'b6-a5' where the first part is the source and the second is the
    destination.
    """
    board = starting_board()
    player = BLACK
    print_board(board)
    while True:
        example = _EXAMPLE_MOVES[player]
        try:
            prompt = input(f"Player {player} move (e.g., {example}): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("Goodbye!")
            break
        if not prompt:
            continue
        if prompt.lower() in _QUIT_COMMANDS:
            print("Goodbye!")
            break
        parts = [p.strip() for p in prompt.split('-')]
        if len(parts) != 2 or not parts[0] or not parts[1]:
            print(
                "Invalid format: use 'src-dst' with exactly one ASCII "
                f"hyphen '-' and both parts non-empty (e.g., {example})."
            )
            continue
        src_str, dst_str = parts
        result, message = try_move(board, src_str, dst_str, player)
        if result:
            player = RED if player == BLACK else BLACK
            print_board(board)
        else:
            print(message)


if __name__ == "__main__":
    main()
