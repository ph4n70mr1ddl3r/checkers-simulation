# Text-Based Checkers Simulation

A simple command-line checkers game for two human players.

## Game Rules

- The board is 8x8, shown with files `a`-`h` (columns) and ranks `1`-`8` (rows).
- Black pieces (`b`) start on rows 0-2 (ranks 8-6), red pieces (`r`) on ranks 1-3 (rows 5-7).
- Players alternate turns, Black first. On your turn enter a move as `src-dst` (e.g., `b6-a5`).
- Supported moves are *simple diagonal moves only*: the source square must contain one of your pieces,
  the destination must be empty, and exactly one square diagonally.
- Captures, jumps, kings, and mandatory-capture rules are not implemented (as documented).
- You can only move your own pieces; invalid moves are rejected and you are asked again.
- Type `quit`, `q`, or `exit` to leave the game (EOF also exits).
- Square input is case-insensitive and tolerates surrounding whitespace (e.g., `B6 - a5` works).

## Running the Game

```bash
python3 checkers.py
```

## Running Tests

```bash
python3 -m unittest test_checkers -v
```

Enjoy!
