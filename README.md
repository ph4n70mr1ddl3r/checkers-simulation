# Text-Based Checkers Simulation

A simple command-line checkers game for two human players.

## Game Rules

- The board is 8×8, shown with columns `a`–`h` and ranks `1`–`8` (rank 8 is the top row, rank 1 the bottom row); empty squares are shown as `.`.
- Black pieces (`b`) start on the dark squares (where 0-based row + column is odd) of rows 0–2 (ranks 8–6); red pieces (`r`) start on the dark squares of rows 5–7 (ranks 3–1). Rows 3–4 (ranks 5–4) are empty; there are 12 pieces per side (24 total).
- Players alternate turns, Black first. On your turn enter a move as `src-dst`; the prompt shows an example opening move for the current color (`b6-a5` for black, `a3-b4` for red).
- **Supported moves:** *simple diagonal moves only* — the source square must contain one of your pieces, the destination must be empty, and the two squares must differ by exactly one row and one column (|Δrow| == |Δcol| == 1). Pieces may move in any of the four diagonal directions (forward and backward are both allowed). Diagonal moves preserve square color, so on the standard starting board all pieces remain on dark squares.
- Captures, jumps, kings, promotion, and mandatory-capture rules are intentionally omitted (see Notes & Limitations).
- The board is printed before the first turn and after each successful move. The turn passes to the opponent only when a move succeeds; invalid input leaves the board and the turn unchanged and re-prompts without reprinting the board.
- Input is case-insensitive and ignores surrounding whitespace; move input also tolerates whitespace around the squares and hyphen (e.g., `B6 - a5` works).

## Running the Game

```bash
python3 checkers.py
```

## Running Tests

```bash
python3 -m unittest test_checkers -v
```

## Notes & Limitations

- Only *simple* diagonal moves are supported; captures, jumps, kings, promotion, and mandatory-capture rules are not implemented, and the game does **not** detect a winner (play continues until a player quits).
- Input format: `src-dst` with exactly one ASCII hyphen (`-`) and both parts non-empty. Whitespace around the squares and hyphen is ignored; extra hyphens or empty parts are rejected as invalid format. Each square is one file letter `a`–`h` and one ASCII rank digit `1`–`8` (multi-character ranks such as `06` or `10` are rejected).
- Type `quit`, `q`, or `exit` (case-insensitive) to leave the game (EOF or Ctrl-C also exits). Blank or whitespace-only input is ignored and re-prompts without changing the turn.
- Requires Python 3.7+ (postponed annotations); no third-party dependencies.
