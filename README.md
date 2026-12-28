# Text-Based Checkers Simulation

A simple command-line checkers game for two human players.

## Game Rules

- The board is 8×8, shown with columns `a`-`h` and ranks `1`-`8` (rank 8 is the top row, rank 1 the bottom row).
- Black pieces (`b`) start on rows 0–2 (ranks 8–6) on the dark squares (where row + column is odd); red pieces (`r`) start on rows 5–7 (ranks 3–1) on the same dark squares. Rows 3–4 (ranks 5–4) are empty; there are 12 pieces per side (24 total).
- Players alternate turns, Black first. On your turn enter a move as `src-dst` (e.g., `b6-a5`).
- The turn passes to the opponent only when a move succeeds; invalid input keeps the current player's turn.
- **Supported moves:** *simple diagonal moves only* — the source square must contain one of your pieces, the destination must be empty, and the two squares must differ by exactly one row and one column (|Δrow| == |Δcol| == 1). Pieces may move in any of the four diagonal directions (forward and backward are both allowed). Diagonal moves preserve square color, so all pieces stay on dark squares.
- Captures, jumps, kings, and mandatory-capture rules are intentionally omitted (see Limitations).
- You may only move your own pieces; invalid moves leave the board and the turn unchanged, and you are asked again.
- Square input is case-insensitive and tolerates surrounding whitespace (e.g., `B6 - a5` works). Rank numbers use the standard checkers convention: rank 8 is the top row, rank 1 is the bottom row.

## Running the Game

```bash
python3 checkers.py
```

## Running Tests

```bash
python3 -m unittest test_checkers -v
```

## Notes & Limitations

- Only *simple* diagonal moves are supported. Capture, jump, king, and promotion mechanics are not implemented.
- Initial setup places black (`b`) on the dark squares (row + column odd) of rows 0–2 and red (`r`) on the dark squares of rows 5–7; all other squares are empty at start.
- Input format: `src-dst`. Splitting on `-` and stripping each part handles optional spaces around the dash.
- Rank numbers must be single digits `1`-`8` with no leading zeros (e.g. `06` is rejected).
- Requires Python 3.7+ (postponed annotations); no third-party dependencies.
- The game does **not** detect a winner; play continues until a player quits.
- Type `quit`, `q`, or `exit` to leave the game (EOF or Ctrl-C also exits).
