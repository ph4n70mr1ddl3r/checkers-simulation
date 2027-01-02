#!/usr/bin/env python3
"""Unit tests for checkers.py."""

import ast
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import checkers
from checkers import (
    BLACK,
    BOARD_SIZE,
    EMPTY,
    HOME_ROWS,
    MAX_FILE,
    MAX_RANK,
    MIN_FILE,
    MIN_RANK,
    RED,
    __version__,
    format_board,
    has_any_move,
    init_board,
    is_diagonal_adjacent,
    legal_moves,
    main,
    parse_square,
    print_board,
    starting_board,
    try_move,
)


class _AlwaysEqual:
    """Value that compares equal to anything, including piece symbols."""

    def __eq__(self, other: object) -> bool:
        return True

    def __repr__(self) -> str:
        return '_AlwaysEqual()'


class _AlwaysEqualStr(str):
    """String value that compares equal to anything but holds other data."""

    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = str.__hash__


INVALID_BOARDS = (
    [],
    [[]],
    [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE - 1)],
    [[EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE + 1)],
    [[EMPTY] * (BOARD_SIZE - 1) for _ in range(BOARD_SIZE)],
    [[EMPTY] * (BOARD_SIZE + 1) for _ in range(BOARD_SIZE)],
    [[EMPTY] * BOARD_SIZE] * BOARD_SIZE,  # aliased rows (same object repeated)
    (lambda row=[EMPTY] * BOARD_SIZE: [row, row] + [row[:] for _ in range(BOARD_SIZE - 2)])(),
    tuple([EMPTY] * BOARD_SIZE for _ in range(BOARD_SIZE)),
    [tuple([EMPTY] * BOARD_SIZE) for _ in range(BOARD_SIZE)],
    [EMPTY * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [[None] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [[123] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [[False] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [[True] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [[''] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [['x'] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [['bb'] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [
        [EMPTY] * (BOARD_SIZE - 1)
        if row == BOARD_SIZE // 2
        else [EMPTY] * BOARD_SIZE
        for row in range(BOARD_SIZE)
    ],
    [
        [EMPTY] * (BOARD_SIZE + 1)
        if row == BOARD_SIZE // 2
        else [EMPTY] * BOARD_SIZE
        for row in range(BOARD_SIZE)
    ],
    [
        tuple([EMPTY] * BOARD_SIZE)
        if row == BOARD_SIZE - 1
        else [EMPTY] * BOARD_SIZE
        for row in range(BOARD_SIZE)
    ],
    [
        [
            'x'
            if (row, col) == (BOARD_SIZE // 2, BOARD_SIZE // 2)
            else EMPTY
            for col in range(BOARD_SIZE)
        ]
        for row in range(BOARD_SIZE)
    ],
    [
        [
            _AlwaysEqual()
            if (row, col) == (BOARD_SIZE // 2, BOARD_SIZE // 2)
            else EMPTY
            for col in range(BOARD_SIZE)
        ]
        for row in range(BOARD_SIZE)
    ],
    [
        [
            _AlwaysEqualStr('x')
            if (row, col) == (BOARD_SIZE // 2, BOARD_SIZE // 2)
            else EMPTY
            for col in range(BOARD_SIZE)
        ]
        for row in range(BOARD_SIZE)
    ],
    [[['b']] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    [[{}] * BOARD_SIZE for _ in range(BOARD_SIZE)],
    'board',
    {},
    None,
)


class TestParseSquare(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_square('b6'), (2, 1))
        self.assertEqual(parse_square('B6'), (2, 1))
        self.assertEqual(parse_square(' a1 '), (7, 0))
        # Boundary squares: rank 8 -> row 0, rank 1 -> row 7.
        self.assertEqual(parse_square('a8'), (0, 0))
        self.assertEqual(parse_square('h8'), (0, 7))
        self.assertEqual(parse_square('a1'), (7, 0))
        self.assertEqual(parse_square('h1'), (7, 7))

    def test_all_board_squares(self):
        for row in range(BOARD_SIZE):
            rank = MAX_RANK - row
            for col in range(BOARD_SIZE):
                file_char = chr(ord(MIN_FILE) + col)
                square = f"{file_char}{rank}"
                with self.subTest(square=square):
                    self.assertEqual(parse_square(square), (row, col))

    def test_invalid_length(self):
        for square in ('', 'A', 'b', 'b6x', '146', 'a10', 'b06', 'b 6'):
            with self.subTest(square=square):
                self.assertIsNone(parse_square(square))

    def test_invalid_characters(self):
        for square in (
            'z9', 'i1', 'a0', 'a9', 'ａ1', 'a①', 'a１', 'ba', 'b-', 'b!',
            '11', '66', '1a',
        ):
            with self.subTest(square=square):
                self.assertIsNone(parse_square(square))

    def test_non_string_input(self):
        for square in (123, None, ['b6'], b'b6'):
            with self.subTest(square=square):
                self.assertIsNone(parse_square(square))

    def test_case_insensitive_spaces(self):
        self.assertEqual(parse_square(' b6 '), (2, 1))
        self.assertEqual(parse_square('H8'), (0, 7))

    def test_tabs_and_newlines_are_stripped(self):
        for square, expected in (
            ('\tb6\n', (2, 1)),
            ('\r\n H8 \t', (0, 7)),
            ('\ta1\r\n', (7, 0)),
        ):
            with self.subTest(square=square):
                self.assertEqual(parse_square(square), expected)

    def test_whitespace_only(self):
        for square in ('   ', '\t\n'):
            with self.subTest(square=square):
                self.assertIsNone(parse_square(square))

    def test_long_digit_rank_is_rejected(self):
        # Must return None instead of raising ValueError from int() on very
        # long digit strings (Python's int-string conversion digit limit).
        for square in ('a' + '1' * 5000, 'a' + '0' * 5000 + '1'):
            with self.subTest(rank_length=len(square) - 1):
                self.assertIsNone(parse_square(square))

    def test_str_subclass_method_overrides_are_ignored(self):
        class _SpoofedStr(str):
            def strip(self) -> str:
                return 'b6'

            def lower(self) -> str:
                return 'b6'

        self.assertIsNone(parse_square(_SpoofedStr('zz')))
        self.assertEqual(parse_square(_SpoofedStr('A1')), (7, 0))


class TestIsDiagonalAdjacent(unittest.TestCase):
    def test_single_diagonal_steps(self):
        for delta_row, delta_col in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            dst = (3 + delta_row, 3 + delta_col)
            with self.subTest(delta_row=delta_row, delta_col=delta_col):
                self.assertTrue(is_diagonal_adjacent(3, 3, *dst))

    def test_non_diagonal_steps(self):
        for dst in ((3, 3), (4, 3), (3, 4), (5, 5), (4, 5), (2, 1)):
            with self.subTest(dst=dst):
                self.assertFalse(is_diagonal_adjacent(3, 3, *dst))


class TestInitBoard(unittest.TestCase):
    def test_empty_8x8(self):
        board = init_board()
        self.assertEqual(len(board), BOARD_SIZE)
        for row in board:
            self.assertEqual(len(row), BOARD_SIZE)
            self.assertTrue(all(cell == EMPTY for cell in row))

    def test_rows_are_independent(self):
        board = init_board()
        board[0][0] = BLACK
        self.assertEqual(board[1][0], EMPTY)
        self.assertEqual(board[0][1], EMPTY)


class TestStartingBoard(unittest.TestCase):
    def test_initial_setup_black_red(self):
        board = starting_board()
        self.assertEqual(len(board), BOARD_SIZE)
        for row in board:
            self.assertEqual(len(row), BOARD_SIZE)
        black_pieces = sum(cell == BLACK for row in board for cell in row)
        red_pieces = sum(cell == RED for row in board for cell in row)
        self.assertEqual(black_pieces, 12)
        self.assertEqual(red_pieces, 12)
        self.assertEqual(black_pieces + red_pieces, 24)

        # Verify middle rows are completely empty.
        for i in range(HOME_ROWS, BOARD_SIZE - HOME_ROWS):
            for j in range(BOARD_SIZE):
                self.assertEqual(
                    board[i][j], EMPTY, f"Row {i} should be empty"
                )

        # Verify even-parity cells (row+col even) are empty everywhere.
        for i in range(BOARD_SIZE):
            for j in range(BOARD_SIZE):
                if (i + j) % 2 == 0:
                    self.assertEqual(
                        board[i][j], EMPTY,
                        f"Cell ({i},{j}) with even parity should be empty",
                    )

        # Verify odd parity cells have correct pieces.
        for i in range(BOARD_SIZE):
            for j in range(BOARD_SIZE):
                if (i + j) % 2 == 1:
                    if i < HOME_ROWS:
                        self.assertEqual(board[i][j], BLACK)
                    elif i >= BOARD_SIZE - HOME_ROWS:
                        self.assertEqual(board[i][j], RED)
                    else:
                        self.assertEqual(board[i][j], EMPTY)

    def test_each_call_returns_fresh_board(self):
        first = starting_board()
        first[0][1] = EMPTY
        self.assertEqual(starting_board()[0][1], BLACK)


class TestFormatBoard(unittest.TestCase):
    def test_matches_print_board_output(self):
        for board in (init_board(), starting_board()):
            with self.subTest(board='starting' if board == starting_board() else 'empty'):
                with redirect_stdout(io.StringIO()) as out:
                    print_board(board)
                self.assertEqual(out.getvalue(), format_board(board) + "\n")

    def test_invalid_board_raises(self):
        for board in INVALID_BOARDS:
            with self.subTest(board=repr(board)):
                with self.assertRaises(ValueError):
                    format_board(board)

    def test_invalid_board_message_matches_print_board(self):
        for board in INVALID_BOARDS:
            with self.subTest(board=repr(board)):
                with self.assertRaises(ValueError) as format_ctx:
                    format_board(board)
                with redirect_stdout(io.StringIO()) as out:
                    with self.assertRaises(ValueError) as print_ctx:
                        print_board(board)
                self.assertEqual(str(format_ctx.exception), str(print_ctx.exception))
                self.assertEqual(out.getvalue(), "")


class TestPrintBoard(unittest.TestCase):
    def test_empty_board_layout(self):
        with redirect_stdout(io.StringIO()) as out:
            print_board(init_board())
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), BOARD_SIZE + 1)
        self.assertEqual(lines[0], "  a b c d e f g h")
        for i, line in enumerate(lines[1:]):
            rank = BOARD_SIZE - i
            expected = f"{rank} " + " ".join([EMPTY] * BOARD_SIZE) + f" {rank}"
            self.assertEqual(line, expected)

    def test_starting_board_matches_coordinates(self):
        with redirect_stdout(io.StringIO()) as out:
            print_board(starting_board())
        lines = out.getvalue().splitlines()[1:]
        # Rank 8 (row 0): b on b8, d8, f8, h8.
        self.assertEqual(lines[0], "8 . b . b . b . b 8")
        # Rank 1 (row 7): r on a1, c1, e1, g1.
        self.assertEqual(lines[7], "1 r . r . r . r . 1")

    def test_printed_cells_match_parse_square_coordinates(self):
        board = starting_board()
        with redirect_stdout(io.StringIO()) as out:
            print_board(board)
        lines = out.getvalue().splitlines()
        expected_header = "  " + " ".join(
            chr(ord(MIN_FILE) + c) for c in range(BOARD_SIZE)
        )
        self.assertEqual(lines[0], expected_header)
        for row in range(BOARD_SIZE):
            rank = MAX_RANK - row
            line = lines[row + 1]
            self.assertEqual(line.split()[0], str(rank))
            self.assertEqual(line.split()[-1], str(rank))
            cells = line.split()[1:-1]
            for col, cell in enumerate(cells):
                square = chr(ord(MIN_FILE) + col) + str(rank)
                self.assertEqual(parse_square(square), (row, col))
                self.assertEqual(
                    cell, board[row][col], f"Mismatch at {square}"
                )

    def test_invalid_board_raises(self):
        for board in INVALID_BOARDS:
            with self.subTest(board=repr(board)):
                with redirect_stdout(io.StringIO()) as out:
                    with self.assertRaises(ValueError):
                        print_board(board)
                self.assertEqual(out.getvalue(), "")

    def test_str_subclass_cells_display_canonical_symbols(self):
        class _NoisyStr(str):
            def __str__(self) -> str:
                return '?'

            __repr__ = str.__repr__

        board = init_board()
        board[2][1] = _NoisyStr(BLACK)
        board[3][0] = _NoisyStr(RED)
        with redirect_stdout(io.StringIO()) as out:
            print_board(board)
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[3], "6 . b . . . . . . 6")
        self.assertEqual(lines[4], "5 r . . . . . . . 5")


class TestTryMove(unittest.TestCase):
    def test_invalid_board_is_rejected(self):
        for board in INVALID_BOARDS:
            with self.subTest(board=repr(board)):
                result, message = try_move(board, 'b6', 'a5', BLACK)
                self.assertFalse(result)
                self.assertIn('Invalid board', message)

    def test_aliased_rows_are_rejected_without_mutation(self):
        row = [EMPTY] * BOARD_SIZE
        board = [row] * BOARD_SIZE
        original_row = row[:]
        result, message = try_move(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn('Invalid board', message)
        self.assertEqual(row, original_row)

    def test_no_piece_source(self):
        board = init_board()
        result, message = try_move(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn("No piece at source 'b6'.", message)

    def test_invalid_player_is_rejected(self):
        for player in (
            'x', BLACK.upper(), ' b', 'r ', '', None, 1, [], _AlwaysEqual(),
            _AlwaysEqualStr('x'),
        ):
            with self.subTest(player=player):
                board = init_board()
                board[2][1] = BLACK
                original = [row[:] for row in board]
                result, message = try_move(board, 'b6', 'a5', player)
                self.assertFalse(result)
                expected = (
                    f"Invalid player: {player!r} "
                    f"(expected BLACK ({BLACK!r}) or RED ({RED!r}))."
                )
                self.assertEqual(message, expected)
                self.assertEqual(board, original)

    def test_source_with_opponent_piece_is_rejected(self):
        # Each color must move only its own pieces; the board stays unchanged.
        for piece, player in ((BLACK, RED), (RED, BLACK)):
            with self.subTest(piece=piece, player=player):
                board = init_board()
                board[2][1] = piece
                original = [row[:] for row in board]
                result, message = try_move(board, 'b6', 'a5', player)
                self.assertFalse(result)
                self.assertIn(f"only move your own pieces ({player})", message)
                self.assertIn("source 'b6'", message)
                self.assertIn(f"contains {piece!r}", message)
                self.assertEqual(board, original)

    def test_dest_occupied(self):
        for occupant in (BLACK, RED):
            with self.subTest(occupant=occupant):
                board = init_board()
                board[2][1] = BLACK
                board[3][0] = occupant  # blocks destination 'a5'
                original = [row[:] for row in board]
                result, message = try_move(board, 'b6', 'a5', BLACK)
                self.assertFalse(result)
                self.assertIn("Destination 'a5' is occupied", message)
                self.assertIn(f"occupied by {occupant!r}", message)
                self.assertEqual(board, original)

    def test_not_diagonal(self):
        board = init_board()
        board[2][1] = BLACK
        original = [row[:] for row in board]
        for dst in ('b6', 'b5', 'b4', 'a6', 'c4', 'a4', 'c6'):
            with self.subTest(dst=dst):
                result, message = try_move(board, 'b6', dst, BLACK)
                self.assertFalse(result)
                self.assertIn("exactly one square diagonally", message)
                self.assertEqual(board, original)

    def test_two_square_diagonal_jump_is_not_a_capture(self):
        board = init_board()
        board[2][1] = BLACK
        board[3][2] = RED  # 'c5' would be jumped over
        original = [row[:] for row in board]
        result, message = try_move(board, 'b6', 'd4', BLACK)
        self.assertFalse(result)
        self.assertIn("exactly one square diagonally", message)
        self.assertEqual(board, original)

    def test_move_onto_own_piece_is_rejected(self):
        # A diagonally adjacent square occupied by your own piece is rejected
        # with the occupancy message and leaves the board unchanged.
        board = init_board()
        board[2][1] = BLACK
        board[3][0] = BLACK  # 'a5' occupied by own piece
        original = [row[:] for row in board]
        result, message = try_move(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn("Destination 'a5' is occupied by 'b'", message)
        self.assertEqual(board, original)

    def test_successful_moves_keep_pieces_on_dark_squares(self):
        # Diagonal steps preserve row+col parity: every legal move keeps the
        # moved piece on a dark square (row+col odd).
        for player, src in ((BLACK, 'b6'), (RED, 'c3')):
            sr, sc = parse_square(src)
            self.assertEqual((sr + sc) % 2, 1)
            for dr in (-1, 1):
                for dc in (-1, 1):
                    dst_row, dst_col = sr + dr, sc + dc
                    if not (0 <= dst_row < BOARD_SIZE
                            and 0 <= dst_col < BOARD_SIZE):
                        continue
                    dst = (chr(ord(MIN_FILE) + dst_col)
                           + str(MAX_RANK - dst_row))
                    with self.subTest(player=player, dst=dst):
                        board = init_board()
                        board[sr][sc] = player
                        result, message = try_move(board, src, dst, player)
                        self.assertTrue(result, message)
                        self.assertEqual((dst_row + dst_col) % 2, 1)
                        self.assertEqual(board[dst_row][dst_col], player)
                        self.assertEqual(board[sr][sc], EMPTY)

    def test_move_from_empty_middle_row_is_rejected(self):
        # Rows 3–4 (ranks 5–4) start empty; no piece there to move.
        board = starting_board()
        original = [row[:] for row in board]
        # d5 maps to row 3, col 3 — a middle row with no piece.
        result, message = try_move(board, 'd5', 'c4', BLACK)
        self.assertFalse(result)
        self.assertIn("No piece at source", message)
        self.assertEqual(board, original)

    def test_source_equals_destination(self):
        board = init_board()
        board[2][1] = BLACK
        original = [row[:] for row in board]
        result, message = try_move(board, 'b6', 'b6', BLACK)
        self.assertFalse(result)
        self.assertIn("exactly one square diagonally", message)
        self.assertEqual(board, original)

    def test_valid_move(self):
        board = init_board()
        board[2][1] = BLACK
        src_row_ref, dst_row_ref = board[2], board[3]
        result, message = try_move(board, 'b6', 'a5', BLACK)
        self.assertTrue(result)
        self.assertEqual(message, "")
        # Mutates the board in place: existing row lists are updated.
        self.assertIs(board[2], src_row_ref)
        self.assertIs(board[3], dst_row_ref)
        # 'b6' -> row 2, col 1; 'a5' -> row 3, col 0
        self.assertEqual(board[3][0], BLACK)
        self.assertEqual(board[2][1], EMPTY)

    def test_str_subclass_cells_use_underlying_content(self):
        class _InvertedStr(str):
            def __eq__(self, other: object) -> bool:
                return False

            def __ne__(self, other: object) -> bool:
                return True

            __hash__ = str.__hash__

        board = init_board()
        board[2][1] = _InvertedStr(BLACK)
        result, message = try_move(
            board, 'b6', 'a5', _InvertedStr(BLACK)
        )
        self.assertTrue(result)
        self.assertEqual(message, '')
        self.assertEqual(board[3][0], BLACK)
        self.assertIs(type(board[3][0]), str)
        self.assertEqual(board[2][1], EMPTY)

    def test_str_subclass_square_arguments_are_accepted(self):
        class _SpoofedStr(str):
            def strip(self) -> str:
                return 'zz'

            def lower(self) -> str:
                return 'zz'

        board = init_board()
        board[2][1] = BLACK
        result, message = try_move(
            board, _SpoofedStr('B6'), _SpoofedStr('A5'), BLACK
        )
        self.assertTrue(result)
        self.assertEqual(message, '')
        self.assertEqual(board[3][0], BLACK)
        self.assertEqual(board[2][1], EMPTY)

    def test_squares_are_case_insensitive_and_tolerate_whitespace(self):
        for src, dst in ((' B6 ', ' A5 '), ('\tB6\n', '\r\nA5\t')):
            with self.subTest(src=src, dst=dst):
                board = init_board()
                board[2][1] = BLACK
                result, message = try_move(board, src, dst, BLACK)
                self.assertTrue(result)
                self.assertEqual(message, "")
                self.assertEqual(board[3][0], BLACK)
                self.assertEqual(board[2][1], EMPTY)

    def test_malformed_squares(self):
        board = init_board()
        board[2][1] = BLACK
        original = [row[:] for row in board]
        expected_hint = (
            f"expected two adjacent characters: one file letter "
            f"{MIN_FILE}-{MAX_FILE} and one ASCII rank digit "
            f"{MIN_RANK}-{MAX_RANK}"
        )
        for src, dst, expected in (
            ('zz', 'a5', "Invalid square: source"),
            ('zz', 'yy', "Invalid square: source"),
            ('i1', 'a5', "Invalid square: source"),
            ('b 6', 'a5', "Invalid square: source"),
            (123, 'a5', "Invalid square: source"),
            ('b6', 'zz', "Invalid square: destination"),
            ('b6', 'a0', "Invalid square: destination"),
            ('b6', 'a 5', "Invalid square: destination"),
            ('b6', 123, "Invalid square: destination"),
        ):
            with self.subTest(src=src, dst=dst):
                result, message = try_move(board, src, dst, BLACK)
                self.assertFalse(result)
                self.assertIn(expected, message)
                self.assertIn(expected_hint, message)
                self.assertEqual(board, original)

    def test_board_unchanged_on_failed_move(self):
        board = init_board()
        board[2][1] = BLACK
        original = [row[:] for row in board]
        for src, dst, player in (('b6', 'a4', BLACK), ('b6', 'b7', RED)):
            with self.subTest(src=src, dst=dst, player=player):
                result, _ = try_move(board, src, dst, player)
                self.assertFalse(result)
                self.assertEqual(board, original)

    def test_validation_order_precedence(self):
        # Invalid board is reported before invalid player and squares.
        result, message = try_move(init_board()[:-1], 'zz', 'yy', 'x')
        self.assertFalse(result)
        self.assertIn('Invalid board', message)

        # Invalid player is reported before malformed squares.
        result, message = try_move(init_board(), 'zz', 'yy', 'x')
        self.assertFalse(result)
        self.assertIn('Invalid player', message)

        # Malformed source is reported before malformed destination.
        board = init_board()
        board[2][1] = BLACK
        result, message = try_move(board, 'zz', 'yy', BLACK)
        self.assertFalse(result)
        self.assertIn('Invalid square: source', message)

        # Malformed destination is reported before checking the source piece.
        result, message = try_move(init_board(), 'b6', 'zz', BLACK)
        self.assertFalse(result)
        self.assertIn('Invalid square: destination', message)

        # Empty source is reported before diagonal geometry.
        result, message = try_move(init_board(), 'b6', 'a4', BLACK)
        self.assertFalse(result)
        self.assertIn('No piece at source', message)

        # Empty source is also reported before destination occupancy.
        board = init_board()
        board[3][0] = RED  # 'a5' is occupied, but 'b6' is empty
        result, message = try_move(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn('No piece at source', message)

        # Ownership is reported before diagonal geometry.
        board = init_board()
        board[2][1] = RED
        result, message = try_move(board, 'b6', 'b5', BLACK)
        self.assertFalse(result)
        self.assertIn('only move your own pieces', message)

        # Ownership is also reported before destination occupancy.
        board = init_board()
        board[2][1] = RED
        board[3][0] = BLACK  # occupied diagonal destination 'a5'
        result, message = try_move(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn('only move your own pieces', message)
        self.assertNotIn('occupied', message)

        # Diagonal geometry is reported before destination occupancy.
        board = init_board()
        board[2][1] = BLACK
        board[3][1] = RED  # 'b5' is occupied but not diagonal from 'b6'
        result, message = try_move(board, 'b6', 'b5', BLACK)
        self.assertFalse(result)
        self.assertIn('exactly one square diagonally', message)
        self.assertNotIn('occupied', message)

    def test_out_of_board_square_is_rejected(self):
        board = init_board()
        board[2][1] = BLACK
        original = [row[:] for row in board]
        for dst in ('i5', 'z1', 'a9'):
            with self.subTest(dst=dst):
                result, message = try_move(board, 'b6', dst, BLACK)
                self.assertFalse(result)
                self.assertIn("Invalid square", message)
                self.assertEqual(board, original)


class TestDirectionAndMoveTypes(unittest.TestCase):
    def test_all_four_diagonal_directions_allowed(self):
        # Both colors may move forward and backward in all four diagonals.
        cases = (
            (BLACK, 'b6', ('a7', 'c7', 'a5', 'c5')),
            (RED, 'c5', ('b6', 'd6', 'b4', 'd4')),
        )
        for piece, src, destinations in cases:
            for dst in destinations:
                with self.subTest(piece=piece, dst=dst):
                    board = init_board()
                    sr, sc = parse_square(src)
                    board[sr][sc] = piece
                    result, _ = try_move(board, src, dst, piece)
                    self.assertTrue(result)
                    self.assertEqual(board[sr][sc], EMPTY)
                    dr, dc = parse_square(dst)
                    self.assertEqual(board[dr][dc], piece)

    def test_corner_moves(self):
        board = init_board()
        board[0][0] = BLACK
        self.assertTrue(try_move(board, 'a8', 'b7', BLACK)[0])
        board[7][7] = RED
        self.assertTrue(try_move(board, 'h1', 'g2', RED)[0])


class _TaggedStr(str):
    """Plain-content str subclass (no comparison overrides) for API checks."""


class TestLegalMoves(unittest.TestCase):
    STARTING_BLACK = [
        'b6-a5', 'b6-c5', 'd6-c5', 'd6-e5', 'f6-e5', 'f6-g5', 'h6-g5',
    ]
    STARTING_RED = [
        'a3-b4', 'c3-b4', 'c3-d4', 'e3-d4', 'e3-f4', 'g3-f4', 'g3-h4',
    ]

    def test_starting_board_black(self):
        board = starting_board()
        self.assertEqual(legal_moves(board, BLACK), self.STARTING_BLACK)

    def test_starting_board_red(self):
        board = starting_board()
        self.assertEqual(legal_moves(board, RED), self.STARTING_RED)

    def test_starting_board_examples_are_the_first_move_of_each_color(self):
        # The interactive prompt examples in main() must be real opening
        # moves, and lead the generated lists (natural iteration order).
        self.assertEqual(legal_moves(starting_board(), BLACK)[0], 'b6-a5')
        self.assertEqual(legal_moves(starting_board(), RED)[0], 'a3-b4')

    def test_returned_moves_are_accepted_by_try_move(self):
        boards = (starting_board(), init_board(), self._mixed_board())
        for board in boards:
            for player in (BLACK, RED):
                for move in legal_moves(board, player):
                    with self.subTest(player=player, move=move):
                        src, dst = move.split('-')
                        work = [row[:] for row in board]
                        result, message = try_move(work, src, dst, player)
                        self.assertEqual(
                            (result, message), (True, ''),
                            f"legal_moves produced a move try_move rejects",
                        )

    def test_list_is_complete_against_independent_enumeration(self):
        # Independently enumerate every (player piece -> empty diagonal)
        # pair via parse_square/is_diagonal_adjacent and require set equality
        # with legal_moves' output on several boards.
        boards = (starting_board(), init_board(), self._mixed_board())
        for board in boards:
            for player in (BLACK, RED):
                expected = set()
                for src_row in range(BOARD_SIZE):
                    for src_col in range(BOARD_SIZE):
                        if board[src_row][src_col] != player:
                            continue
                        for dst_row in range(BOARD_SIZE):
                            for dst_col in range(BOARD_SIZE):
                                if board[dst_row][dst_col] != EMPTY:
                                    continue
                                if not is_diagonal_adjacent(
                                    src_row, src_col, dst_row, dst_col
                                ):
                                    continue
                                src = chr(ord(MIN_FILE) + src_col) + str(
                                    MAX_RANK - src_row
                                )
                                dst = chr(ord(MIN_FILE) + dst_col) + str(
                                    MAX_RANK - dst_row
                                )
                                expected.add(f"{src}-{dst}")
                self.assertEqual(
                    set(legal_moves(board, player)), expected,
                    f"move set mismatch for {player} "
                    f"on board={board!r}",
                )

    def test_order_is_deterministic_row_major(self):
        # Scattered pieces: sources ordered row-major; destinations per
        # source ordered up-left, up-right, down-left, down-right.
        board = init_board()
        board[3][3] = BLACK  # d5
        board[1][1] = BLACK  # b7
        moves = legal_moves(board, BLACK)
        self.assertEqual(
            moves,
            [
                'b7-a8', 'b7-c8', 'b7-a6', 'b7-c6',
                'd5-c6', 'd5-e6', 'd5-c4', 'd5-e4',
            ],
        )

    def test_empty_board_has_no_moves(self):
        board = init_board()
        self.assertEqual(legal_moves(board, BLACK), [])
        self.assertEqual(legal_moves(board, RED), [])

    def test_edge_pieces_do_not_wrap_around_the_board(self):
        # A piece on file a must not generate a move to column -1, and a
        # piece on rank 8 must not generate a move to row -1.
        board = init_board()
        board[0][0] = BLACK  # a8: only down-right exists
        self.assertEqual(legal_moves(board, BLACK), ['a8-b7'])
        board = init_board()
        board[7][7] = RED  # h1: only up-left exists
        self.assertEqual(legal_moves(board, RED), ['h1-g2'])

    def test_board_is_not_mutated(self):
        for board in (starting_board(), self._mixed_board()):
            for player in (BLACK, RED):
                original = [row[:] for row in board]
                legal_moves(board, player)
                self.assertEqual(board, original)

    def test_invalid_board_raises_format_board_message(self):
        for board in INVALID_BOARDS:
            with self.subTest(board=repr(board)):
                with self.assertRaises(ValueError) as ctx:
                    legal_moves(board, BLACK)
                with self.assertRaises(ValueError) as fmt_ctx:
                    format_board(board)
                self.assertEqual(
                    str(ctx.exception), str(fmt_ctx.exception)
                )

    def test_invalid_player_raises_try_move_message(self):
        for player in ('x', BLACK.upper(), ' b', 'r ', '', None, 1, []):
            with self.subTest(player=player):
                with self.assertRaises(ValueError) as ctx:
                    legal_moves(starting_board(), player)
                self.assertEqual(
                    str(ctx.exception),
                    (
                        f"Invalid player: {player!r} "
                        f"(expected BLACK ({BLACK!r}) or RED ({RED!r}))."
                    ),
                )

    def test_str_subclass_cells_are_handled_by_content(self):
        board = [
            [_TaggedStr(EMPTY)] * BOARD_SIZE for _ in range(BOARD_SIZE)
        ]
        board[2][1] = _TaggedStr(BLACK)  # b6
        moves = legal_moves(board, BLACK)
        self.assertEqual(
            moves, ['b6-a7', 'b6-c7', 'b6-a5', 'b6-c5']
        )
        # A str-subclass player value is accepted or rejected by its exact
        # content, mirroring try_move: _TaggedStr(BLACK) reads as BLACK and
        # yields the same move list.
        self.assertEqual(legal_moves(board, _TaggedStr(BLACK)), moves)
        with self.assertRaises(ValueError):
            legal_moves(board, _TaggedStr('x'))

    def test_occupied_or_missing_diagonals_produce_no_moves(self):
        # A piece fully boxed in by friendly pieces has no moves of its own,
        # even though the blocking pieces themselves may still be able to
        # move; verify via try_move that every diagonal from d5 is refused.
        board = init_board()
        board[3][3] = BLACK  # d5
        board[2][2] = BLACK  # c6 blocks up-left
        board[2][4] = BLACK  # e6 blocks up-right
        board[4][2] = BLACK  # c4 blocks down-left
        board[4][4] = BLACK  # e4 blocks down-right
        self.assertFalse(
            any(m.startswith('d5-') for m in legal_moves(board, BLACK))
        )
        for dst in ('c6', 'e6', 'c4', 'e4'):
            with self.subTest(dst=dst):
                result, message = try_move(board, 'd5', dst, BLACK)
                self.assertFalse(result)
                self.assertIn("Destination", message)
                self.assertIn("is occupied", message)

    def test_has_any_move_matches_legal_moves(self):
        boards = (starting_board(), init_board(), self._mixed_board())
        for board in boards:
            for player in (BLACK, RED):
                with self.subTest(player=player):
                    self.assertEqual(
                        has_any_move(board, player),
                        bool(legal_moves(board, player)),
                    )

    def test_has_any_move_starting_boards(self):
        self.assertTrue(has_any_move(starting_board(), BLACK))
        self.assertTrue(has_any_move(starting_board(), RED))
        # Boxed-in piece: its owner has nothing (see the occupied test above
        # for d5); the blockers do, so query the boxed-in color alone.
        board = init_board()
        board[3][3] = BLACK
        board[2][2] = RED
        board[2][4] = RED
        board[4][2] = RED
        board[4][4] = RED
        self.assertFalse(has_any_move(board, BLACK))
        self.assertTrue(has_any_move(board, RED))

    def test_has_any_move_invalid_inputs_raise(self):
        for board in INVALID_BOARDS:
            with self.subTest(board=repr(board)):
                with self.assertRaises(ValueError) as ctx:
                    has_any_move(board, BLACK)
                with self.assertRaises(ValueError) as fmt_ctx:
                    format_board(board)
                self.assertEqual(str(ctx.exception), str(fmt_ctx.exception))
        with self.assertRaises(ValueError) as ctx:
            has_any_move(starting_board(), 'x')
        self.assertIn('Invalid player', str(ctx.exception))

    @staticmethod
    def _mixed_board():
        """A mid-game-looking board with moves for both colors."""
        board = init_board()
        board[2][1] = BLACK  # b6
        board[3][2] = BLACK  # c5
        board[4][3] = RED    # d4
        board[5][4] = RED    # e3
        board[0][5] = RED    # f8
        board[7][2] = BLACK  # c1
        return board


class TestMain(unittest.TestCase):
    def _run_main(self, inputs):
        """Run main() with scripted inputs.

        Returns (prompts, printed output).
        """
        prompts = []
        responses = iter(inputs)

        def fake_input(prompt=''):
            prompts.append(prompt)
            response = next(responses)
            if (
                isinstance(response, type)
                and issubclass(response, BaseException)
            ):
                raise response()
            return response

        with patch('builtins.input', side_effect=fake_input):
            with redirect_stdout(io.StringIO()) as out:
                main()
        return prompts, out.getvalue()

    def test_turn_alternation(self):
        # Black moves first; a black-only move must be rejected on red's turn;
        # red's own move then succeeds and returns the turn to black.
        prompts, output = self._run_main(['b6-a5', 'd6-c5', 'a3-b4', 'quit'])
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'r', 'r', 'b'])
        self.assertIn('only move your own pieces (r)', output)
        self.assertTrue(output.rstrip().endswith('Goodbye!'))

    def test_spaced_input_and_case_insensitivity(self):
        prompts, output = self._run_main([
            '\t B6 - a5 \t', ' A3 - b4 ', '\tD6\t-\tC5\t', 'quit',
        ])
        self.assertEqual(
            [p.split()[1] for p in prompts], ['b', 'r', 'b', 'r']
        )
        self.assertNotIn('Invalid', output)
        self.assertTrue(output.rstrip().endswith('Goodbye!'))

    def test_invalid_format_does_not_switch_player(self):
        # The malformed input keeps black's turn so 'b6-a5' is accepted,
        # handing the turn to red for the final prompt.
        prompts, output = self._run_main(['b6', 'b6-a5', 'quit'])
        self.assertIn("Invalid format: use 'src-dst'", output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r'])

    def test_invalid_move_does_not_switch_player(self):
        # 'a1-b2' is red's piece, so black keeps the turn and re-prompts with
        # black's example; 'b6-a5' then succeeds and hands the turn to red.
        prompts, output = self._run_main(['a1-b2', 'b6-a5', 'quit'])
        self.assertIn('only move your own pieces', output)
        self.assertEqual(
            prompts,
            [
                'Player b move (e.g., b6-a5): ',
                'Player b move (e.g., b6-a5): ',
                'Player r move (e.g., a3-b4): ',
            ],
        )

    def test_invalid_format_uses_current_player_example(self):
        # The format guidance quotes the opening example for the side to move.
        prompts, output = self._run_main(['b6', 'b6-a5', 'a3', 'quit'])
        for example in ('b6-a5', 'a3-b4'):
            self.assertIn(
                "Invalid format: use 'src-dst' with exactly one ASCII "
                f"hyphen '-' and both parts non-empty (e.g., {example}).",
                output,
            )
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r', 'r'])

    def test_invalid_square_does_not_switch_player(self):
        # 'zz-a5' has a malformed source, so black keeps the turn and
        # 'b6-a5' succeeds, handing the turn to red for the final prompt.
        prompts, output = self._run_main(['zz-a5', 'b6-a5', 'quit'])
        self.assertIn("Invalid square", output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r'])

    def test_internal_square_whitespace_is_invalid_square(self):
        # Whitespace inside a square is rejected as a malformed square and
        # keeps the turn, unlike whitespace between a square and the hyphen.
        prompts, output = self._run_main([
            'b 6-a5', 'b6-a 5', 'b\t6-a5', 'b6-a\t5', 'b6-a5', 'quit',
        ])
        self.assertEqual(output.count("Invalid square"), 4)
        self.assertEqual(
            [p.split()[1] for p in prompts], ['b', 'b', 'b', 'b', 'b', 'r']
        )

    def test_empty_input_is_ignored(self):
        prompts, output = self._run_main(['', '   ', '\t\n', 'quit'])
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'b', 'b'])
        self.assertNotIn('Invalid', output)

    def test_board_printed_at_start_and_after_successful_moves_only(self):
        prompts, output = self._run_main([
            'b6', '', 'b6-a5', 'a3-a4', 'a3-b4', 'quit',
        ])
        # Printed once before the first prompt and once per successful move;
        # blank and invalid input do not reprint the unchanged board.
        self.assertTrue(output.startswith("  a b c d e f g h"))
        self.assertEqual(output.count("  a b c d e f g h"), 3)
        self.assertEqual(
            [p.split()[1] for p in prompts],
            ['b', 'b', 'b', 'r', 'r', 'b'],
        )

    def test_quit_commands(self):
        commands = ('quit', 'q', 'exit', 'QUIT', 'ExIt', ' Q ', '\tq\n')
        for command in commands:
            with self.subTest(command=command):
                _, output = self._run_main([command])
                self.assertTrue(output.rstrip().endswith('Goodbye!'))

    def test_eof_and_keyboard_interrupt(self):
        for error in (EOFError, KeyboardInterrupt):
            with self.subTest(error=error):
                with patch('builtins.input', side_effect=error):
                    with redirect_stdout(io.StringIO()) as out:
                        main()
            self.assertTrue(out.getvalue().rstrip().endswith('Goodbye!'))

    def test_multiturn_gameplay(self):
        # Several consecutive successful moves by both sides update the board
        # and keep alternating turns.
        prompts, output = self._run_main([
            'b6-a5', 'a3-b4', 'd6-c5', 'c3-d4', 'quit',
        ])
        self.assertEqual(
            [p.split()[1] for p in prompts], ['b', 'r', 'b', 'r', 'b']
        )
        self.assertNotIn('Invalid', output)
        self.assertIn('5 b . b . . . . . 5', output)  # black on a5 and c5
        self.assertIn('4 . r . r . . . . 4', output)  # red on b4 and d4
        self.assertTrue(output.rstrip().endswith('Goodbye!'))

    def test_invalid_format_multiple_hyphens(self):
        # Multiple hyphens should be rejected and not switch player.
        prompts, output = self._run_main(['b6-a5-x', 'b6-a5', 'quit'])
        self.assertIn("Invalid format: use 'src-dst'", output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r'])

    def test_non_ascii_hyphen_is_invalid_format(self):
        # Only an ASCII hyphen separates source and destination; typographic
        # dashes are reported as invalid format and keep the turn.
        prompts, output = self._run_main(['b6\u2013a5', 'b6-a5', 'quit'])
        self.assertIn("Invalid format: use 'src-dst'", output)
        self.assertIn("one ASCII hyphen", output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r'])

    def test_empty_move_parts_are_invalid_format(self):
        # A missing source or destination is a format error, not an invalid
        # square, and must not switch the player's turn.
        prompts, output = self._run_main(['- a5', 'b6 -', '-', 'quit'])
        self.assertEqual(output.count("Invalid format: use 'src-dst'"), 3)
        self.assertIn("both parts non-empty", output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'b', 'b'])

    def test_move_validation_errors_keep_turn_and_do_not_reprint(self):
        # Empty source, malformed destination, non-diagonal move, and occupied
        # destination all report their error, keep the turn, and do not
        # reprint the board.
        prompts, output = self._run_main([
            'b4-a5', 'b6-z9', 'b6-b5', 'b6-a5', 'a3-b2', 'a3-b4', 'quit',
        ])
        self.assertEqual(
            [p.split()[1] for p in prompts],
            ['b', 'b', 'b', 'b', 'r', 'r', 'b'],
        )
        self.assertIn("No piece at source 'b4'", output)
        self.assertIn("Invalid square: destination 'z9'", output)
        self.assertIn('exactly one square diagonally', output)
        self.assertIn("Destination 'b2' is occupied by 'r'", output)
        # Initial board plus one print per successful move (b6-a5, a3-b4).
        self.assertEqual(output.count('  a b c d e f g h'), 3)

    def test_prompt_shows_opening_example_for_current_player(self):
        prompts, _ = self._run_main(['b6-a5', 'quit'])
        self.assertEqual(
            prompts,
            [
                'Player b move (e.g., b6-a5): ',
                'Player r move (e.g., a3-b4): ',
            ],
        )
        # Each example is a valid opening move on the starting board.
        self.assertTrue(try_move(starting_board(), 'b6', 'a5', BLACK)[0])
        self.assertTrue(try_move(starting_board(), 'a3', 'b4', RED)[0])


class TestAllConsistency(unittest.TestCase):
    """Checks constants, version, and that __all__ matches the public API."""

    def test_all_is_sorted(self):
        self.assertEqual(checkers.__all__, sorted(checkers.__all__))

    def test_all_has_no_duplicates(self):
        self.assertEqual(len(checkers.__all__), len(set(checkers.__all__)))

    def test_all_names_exist(self):
        for name in checkers.__all__:
            self.assertTrue(
                hasattr(checkers, name),
                f"{name!r} is listed in __all__ but does not exist",
            )

    def test_all_exports_full_public_api(self):
        with open(checkers.__file__, encoding='utf-8') as f:
            tree = ast.parse(f.read())
        defined = set()
        for node in tree.body:
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ):
                defined.add(node.name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        defined.add(target.id)
        public = {name for name in defined if not name.startswith('_')}
        public.add('__version__')
        self.assertEqual(set(checkers.__all__), public)

    def test_constants_are_consistent(self):
        self.assertEqual(BOARD_SIZE, 8)
        self.assertEqual(MIN_RANK, 1)
        self.assertEqual(MAX_RANK, BOARD_SIZE)
        self.assertEqual(MIN_FILE, 'a')
        self.assertEqual(MAX_FILE, chr(ord(MIN_FILE) + BOARD_SIZE - 1))
        self.assertEqual(HOME_ROWS, 3)
        self.assertEqual(BOARD_SIZE - 2 * HOME_ROWS, 2)

    def test_version_is_exported(self):
        self.assertIsInstance(__version__, str)
        self.assertTrue(__version__)
        self.assertIn('__version__', checkers.__all__)

    def test_invalid_board_message_matches_between_print_and_try_move(self):
        for board in INVALID_BOARDS:
            with self.subTest(board=repr(board)):
                with self.assertRaises(ValueError) as ctx:
                    print_board(board)
                result, message = try_move(board, 'b6', 'a5', BLACK)
                self.assertFalse(result)
                self.assertEqual(str(ctx.exception), message)

    def test_invalid_board_message_states_structure_and_cell_values(self):
        with self.assertRaises(ValueError) as ctx:
            print_board(None)
        message = str(ctx.exception)
        self.assertIn(f"{BOARD_SIZE} rows", message)
        self.assertIn(f"each row a list of {BOARD_SIZE} cells", message)
        for name, symbol in (
            ("EMPTY", EMPTY), ("BLACK", BLACK), ("RED", RED)
        ):
            self.assertIn(f"{name} ({symbol!r})", message)


if __name__ == '__main__':
    unittest.main()
