# Text-Based Checkers Simulation

A simple command-line checkers game for two human players.

## Game Rules

- The board is 8×8, shown with columns `a`–`h` from left to right and ranks
  `1`–`8` (rank 8 is the top row, rank 1 the bottom row); empty squares are
  shown as `.`.
- Black pieces (`b`) start on the dark squares (where row and column are
  0-based, with row 0 = rank 8 at the top and column 0 = file `a` at the left,
  and their sum is odd) of rows 0–2 (ranks 8–6); red pieces (`r`) start on the
  dark squares of rows 5–7 (ranks 3–1). Rows 3–4 (ranks 5–4) are empty; there
  are 12 pieces per side (24 total).
- Players alternate turns, Black first. On your turn enter a move as `src-dst`;
  the prompt identifies the side to move by its piece symbol (`b` or `r`) and
  shows an opening-move example for that color — e.g.,
  `Player b move (e.g., b6-a5):` for black and `Player r move (e.g., a3-b4):`
  for red.
- **Supported moves:** *simple diagonal moves only* — the source square must
  contain one of your pieces, the two squares must differ by exactly one row
  and one column (|Δrow| == |Δcol| == 1), and the destination must be empty.
  Pieces may move in any of the four diagonal directions (forward and
  backward are both allowed). Diagonal moves preserve square color, so on the
  standard starting board all pieces remain on dark squares.
- Captures, jumps, kings, promotion, and mandatory-capture rules are
  intentionally omitted (see Notes & Limitations).
- The board is printed before the first turn and after each successful move.
  The turn passes to the opponent only when a move succeeds; invalid input
  leaves the board and the turn unchanged and re-prompts without reprinting
  the board.
- Both move and quit input are case-insensitive and ignore surrounding
  whitespace; move input also tolerates whitespace between each square and the
  hyphen (e.g., `B6 - a5` works).

## Running the Game

```bash
python3 checkers.py
```

## Running Tests

```bash
python3 -m unittest test_checkers -v
```

## Module API

`checkers.py` doubles as an importable module; the helpers it exports
(see `__all__`) are the building blocks the game itself uses:

- `starting_board()` / `init_board()` — board constructors.
- `parse_square(square)` — `'b6'` → `(row, col)` board indices, or `None`.
- `is_diagonal_adjacent(...)` — one-square diagonal test.
- `try_move(board, src, dst, player)` — validate and apply one simple move.
- `legal_moves(board, player)` — enumerate every simple move `player` can
  make, as `'src-dst'` strings in a deterministic order. Each returned move
  is accepted by `try_move` on the same board, and no other move is;
  raises `ValueError` for an invalid board or player. Returns `[]` when the
  player has no legal move (the game does not treat that as a win).
- `has_any_move(board, player)` — early-exit `len(legal_moves(...)) > 0`:
  stops at the first playable piece/destination instead of building the
  list; same `ValueError` contract.
- `format_board(board)` / `print_board(board)` — render the board with file
  and rank labels.

## Notes & Limitations

- Only *simple* diagonal moves are supported; captures, jumps, kings,
  promotion, and mandatory-capture rules are not implemented, and the game
  does **not** detect a winner (play continues until a player quits).
- Input format: `src-dst` with exactly one ASCII hyphen (`-`) and both parts
  non-empty. Whitespace between each square and the hyphen is ignored, as is
  surrounding whitespace on the whole input; extra hyphens or empty parts are
  rejected as invalid format. After trimming surrounding whitespace, each
  square is exactly two adjacent characters: one file letter `a`–`h` followed
  by one ASCII rank digit `1`–`8` (internal whitespace such as `b 6` and
  multi-character ranks such as `06` or `10` are rejected).
- Type `quit`, `q`, or `exit` (case-insensitive) to leave the game (EOF or
  Ctrl-C also exits). Blank or whitespace-only input is ignored and re-prompts
  without changing the turn.
- Requires Python 3.7+ (postponed annotations); no third-party dependencies.
