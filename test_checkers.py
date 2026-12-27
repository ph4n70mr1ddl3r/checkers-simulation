#!/usr/bin/env python3
"""Unit tests for checkers.py."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from checkers import (
    BOARD_SIZE,
    BLACK,
    EMPTY,
    RED,
    init_board,
    main,
    parse_square,
    print_board,
    starting_board,
    try_move,
)


def _try_move_quiet(board, src, dst, player):
    """Call try_move while capturing its printed feedback."""
    with redirect_stdout(io.StringIO()) as out:
        result = try_move(board, src, dst, player)
    return result, out.getvalue()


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

    def test_invalid_length(self):
        for square in ('', 'b', 'b6x', 'a10'):
            with self.subTest(square=square):
                self.assertIsNone(parse_square(square))

    def test_invalid_characters(self):
        for square in ('z9', 'A', 'i1', 'a0', '146', 'ａ1', 'a①'):
            with self.subTest(square=square):
                self.assertIsNone(parse_square(square))

    def test_non_string_input(self):
        for square in (123, None, ['b6'], b'b6'):
            with self.subTest(square=square):
                self.assertIsNone(parse_square(square))

    def test_case_insensitive_spaces(self):
        self.assertEqual(parse_square(' b6 '), (2, 1))
        self.assertEqual(parse_square('H8'), (0, 7))


class TestParseSquareEdge(unittest.TestCase):
    def test_rank_zero_is_invalid(self):
        self.assertIsNone(parse_square('b0'))

    def test_fullwidth_characters_are_invalid(self):
        self.assertIsNone(parse_square('ａ1'))

    def test_non_digit_rank(self):
        # Non-digit rank characters are invalid.
        for square in ('ba', 'b-', 'b!'):
            with self.subTest(square=square):
                self.assertIsNone(parse_square(square))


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
        black_pieces = sum(cell == BLACK for row in board for cell in row)
        red_pieces = sum(cell == RED for row in board for cell in row)
        self.assertEqual(black_pieces, 12)
        self.assertEqual(red_pieces, 12)
        self.assertEqual(black_pieces + red_pieces, 24)

        # Verify middle rows (3-4) are completely empty.
        for i in range(3, 5):
            for j in range(BOARD_SIZE):
                self.assertEqual(board[i][j], EMPTY, f"Row {i} should be empty")

        # Verify even parity cells (where row+col is even) are empty everywhere.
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
                    if i < 3:
                        self.assertEqual(board[i][j], BLACK)
                    elif i > 4:
                        self.assertEqual(board[i][j], RED)
                    else:
                        self.assertEqual(board[i][j], EMPTY)

    def test_each_call_returns_fresh_board(self):
        first = starting_board()
        first[0][1] = EMPTY
        self.assertEqual(starting_board()[0][1], BLACK)


class TestPrintBoard(unittest.TestCase):
    def test_empty_board_layout(self):
        with redirect_stdout(io.StringIO()) as out:
            print_board(init_board())
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), BOARD_SIZE + 1)
        self.assertEqual(lines[0], "  a b c d e f g h")
        for i, line in enumerate(lines[1:]):
            rank = BOARD_SIZE - i
            self.assertEqual(line, f"{rank} " + " ".join([EMPTY] * BOARD_SIZE) + f" {rank}")

    def test_starting_board_matches_coordinates(self):
        with redirect_stdout(io.StringIO()) as out:
            print_board(starting_board())
        lines = out.getvalue().splitlines()[1:]
        # Rank 8 (row 0): b on b8, d8, f8, h8.
        self.assertEqual(lines[0], "8 . b . b . b . b 8")
        # Rank 1 (row 7): r on a1, c1, e1, g1.
        self.assertEqual(lines[7], "1 r . r . r . r . 1")


class TestTryMove(unittest.TestCase):
    def test_no_piece_source(self):
        board = init_board()
        result, message = _try_move_quiet(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn("No piece at source", message)

    def test_wrong_player(self):
        board = init_board()
        board[2][1] = BLACK
        result, message = _try_move_quiet(board, 'b6', 'a5', RED)
        self.assertFalse(result)
        self.assertIn("only move your own pieces", message)

    def test_source_with_opponent_piece_is_rejected(self):
        board = init_board()
        board[2][1] = RED  # source holds opponent's piece
        result, message = _try_move_quiet(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn("only move your own pieces (b)", message)

    def test_dest_occupied(self):
        board = init_board()
        board[2][1] = BLACK
        board[3][0] = BLACK  # own piece blocks destination 'a5'
        original = [row[:] for row in board]
        result, message = _try_move_quiet(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn("occupied", message)
        self.assertEqual(board, original)

    def test_dest_occupied_by_opponent(self):
        """Destination occupied by an opponent piece should also be rejected."""
        board = init_board()
        board[2][1] = BLACK
        board[3][0] = RED  # opponent's piece occupies destination 'a5'
        original = [row[:] for row in board]
        result, message = _try_move_quiet(board, 'b6', 'a5', BLACK)
        self.assertFalse(result)
        self.assertIn("occupied", message)
        self.assertEqual(board, original)

    def test_not_diagonal(self):
        board = init_board()
        board[2][1] = BLACK
        for dst in ('b6', 'b4', 'c4', 'a4', 'c6'):
            with self.subTest(dst=dst):
                result, message = _try_move_quiet(board, 'b6', dst, BLACK)
                self.assertFalse(result)
                self.assertIn("exactly one square diagonally", message)
                self.assertEqual(board[2][1], BLACK)

    def test_two_square_diagonal_jump_is_not_a_capture(self):
        board = init_board()
        board[2][1] = BLACK
        board[3][2] = RED  # 'c5' would be jumped over
        original = [row[:] for row in board]
        result, message = _try_move_quiet(board, 'b6', 'd4', BLACK)
        self.assertFalse(result)
        self.assertIn("exactly one square diagonally", message)
        self.assertEqual(board, original)

    def test_valid_move(self):
        board = init_board()
        board[2][1] = BLACK
        result, _ = _try_move_quiet(board, 'b6', 'a5', BLACK)
        self.assertTrue(result)
        # 'b6' -> row 2, col 1; 'a5' -> row 3, col 0
        self.assertEqual(board[3][0], BLACK)
        self.assertEqual(board[2][1], EMPTY)

    def test_malformed_squares(self):
        board = init_board()
        board[2][1] = BLACK
        original = [row[:] for row in board]
        for src, dst in (('zz', 'a5'), ('b6', 'zz'), ('i1', 'a5'), ('b6', 'a0'), (123, 'a5')):
            with self.subTest(src=src, dst=dst):
                result, message = _try_move_quiet(board, src, dst, BLACK)
                self.assertFalse(result)
                self.assertIn("Invalid square", message)
                self.assertEqual(board, original)

    def test_board_unchanged_on_failed_move(self):
        board = init_board()
        board[2][1] = BLACK
        original = [row[:] for row in board]
        _try_move_quiet(board, 'b6', 'a4', BLACK)  # not diagonal
        _try_move_quiet(board, 'b6', 'b7', RED)    # wrong player
        self.assertEqual(board, original)

    def test_out_of_board_square_is_rejected(self):
        board = init_board()
        board[2][1] = BLACK
        original = [row[:] for row in board]
        for dst in ('i5', 'z1', 'a9'):
            with self.subTest(dst=dst):
                result, message = _try_move_quiet(board, 'b6', dst, BLACK)
                self.assertFalse(result)
                self.assertIn("Invalid square", message)
                self.assertEqual(board, original)


class TestDirectionAndMoveTypes(unittest.TestCase):
    def test_all_four_diagonal_directions_allowed(self):
        # 'b6' = (2, 1); its four diagonal neighbors are a7, c7, a5, c5.
        for dst in ('a7', 'c7', 'a5', 'c5'):
            with self.subTest(dst=dst):
                board = init_board()
                board[2][1] = BLACK
                result, _ = _try_move_quiet(board, 'b6', dst, BLACK)
                self.assertTrue(result)
                self.assertEqual(board[2][1], EMPTY)
                self.assertEqual(board[parse_square(dst)[0]][parse_square(dst)[1]], BLACK)

    def test_black_moves_toward_low_ranks(self):
        board = init_board()
        board[2][1] = BLACK
        self.assertTrue(_try_move_quiet(board, 'b6', 'a5', BLACK)[0])

    def test_black_moves_toward_high_ranks(self):
        board = init_board()
        board[2][1] = BLACK
        self.assertTrue(_try_move_quiet(board, 'b6', 'a7', BLACK)[0])

    def test_red_moves_toward_high_ranks(self):
        board = init_board()
        board[3][0] = RED
        self.assertTrue(_try_move_quiet(board, 'a5', 'b6', RED)[0])

    def test_red_moves_toward_low_ranks(self):
        board = init_board()
        board[3][0] = RED
        self.assertTrue(_try_move_quiet(board, 'a5', 'b4', RED)[0])

    def test_corner_moves(self):
        board = init_board()
        board[0][0] = BLACK
        self.assertTrue(_try_move_quiet(board, 'a8', 'b7', BLACK)[0])
        board[7][7] = RED
        self.assertTrue(_try_move_quiet(board, 'h1', 'g2', RED)[0])


class TestMain(unittest.TestCase):
    def _run_main(self, inputs):
        """Run main() with scripted inputs; return (prompts, printed output)."""
        prompts = []
        responses = iter(inputs)

        def fake_input(prompt=''):
            prompts.append(prompt)
            response = next(responses)
            if isinstance(response, type) and issubclass(response, BaseException):
                raise response()
            return response

        with patch('builtins.input', side_effect=fake_input), redirect_stdout(io.StringIO()) as out:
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
        prompts, output = self._run_main([' B6 - a5 ', ' A3 - b4 ', 'quit'])
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'r', 'b'])
        self.assertNotIn('Invalid', output)
        self.assertTrue(output.rstrip().endswith('Goodbye!'))

    def test_invalid_format_does_not_switch_player(self):
        # The malformed input keeps black's turn so 'b6-a5' is accepted,
        # handing the turn to red for the final prompt.
        prompts, output = self._run_main(['b6', 'b6-a5', 'quit'])
        self.assertIn("Invalid format: use 'src-dst'", output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r'])

    def test_invalid_move_does_not_switch_player(self):
        # 'a1-b2' is red's piece, so black keeps the turn and 'b6-a5' succeeds.
        prompts, output = self._run_main(['a1-b2', 'b6-a5', 'quit'])
        self.assertIn('only move your own pieces', output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r'])

    def test_invalid_square_does_not_switch_player(self):
        # 'zz-a5' has a malformed source, so black keeps the turn and
        # 'b6-a5' succeeds, handing the turn to red for the final prompt.
        prompts, output = self._run_main(['zz-a5', 'b6-a5', 'quit'])
        self.assertIn("Invalid square", output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r'])

    def test_empty_input_is_ignored(self):
        prompts, output = self._run_main(['', 'quit'])
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b'])
        self.assertNotIn('Invalid', output)

    def test_quit_commands(self):
        for command in ('quit', 'q', 'exit', 'QUIT', ' Q '):
            with self.subTest(command=command):
                _, output = self._run_main([command])
                self.assertTrue(output.rstrip().endswith('Goodbye!'))

    def test_eof_and_keyboard_interrupt(self):
        for error in (EOFError, KeyboardInterrupt):
            with self.subTest(error=error), patch('builtins.input', side_effect=error), redirect_stdout(io.StringIO()) as out:
                main()
            self.assertTrue(out.getvalue().rstrip().endswith('Goodbye!'))

    def test_invalid_format_multiple_dashes(self):
        # Multiple dashes should be rejected and not switch player.
        prompts, output = self._run_main(['b6-a5-x', 'b6-a5', 'quit'])
        self.assertIn("Invalid format: use 'src-dst'", output)
        self.assertEqual([p.split()[1] for p in prompts], ['b', 'b', 'r'])


if __name__ == '__main__':
    unittest.main()
