# Text-Based Checkers Simulation

A simple command-line checkers game for two human players.

## Game Rules

- The board is 8×8, shown with columns `a`-`h` and ranks `1`-`8` (rank 8 is the top row, rank 1 the bottom row).
- Black pieces (`b`) start on rows 0–2 (ranks 8–6) in odd columns; red pieces (`r`) start on rows 5–7 (ranks 1–3) in odd columns.
- Players alternate turns, Black first. On your turn enter a move as `src-dst` (e.g., `b6-a5`).
- **Supported moves:** *simple diagonal moves only* — the source square must contain one of your pieces, the destination must be empty, and the two squares must differ by exactly one row and one column (|Δrow|, |Δcol| == 1).
- Captures, jumps, kings, and mandatory-capture rules are intentionally omitted (see Limitations).
- You may only move your own pieces; invalid moves are rejected and you are asked again.
- Square input is case-insensitive and tolerates surrounding whitespace (e.g., `B6 - a5` works).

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
- Initial setup places black (`b`) on odd columns in rows 0–2 and red (`r`) on odd columns in rows 5–7; all other squares are empty at start.
- Input format: `src-dst`. Splitting on `-` and stripping each part handles optional spaces around the dash.
- The game does **not** detect a winner; play continues until a player runs `quit`, `q`, or `exit`.
- Type `quit`, `q`, or `exit` to leave the game (EOF also exits).
