#!/usr/bin/env python3
"""Unit tests for checkers.py."""

import unittest
from checkers import BOARD_SIZE, init_board, parse_square, starting_board, try_move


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
        self.assertIsNone(parse_square('b'))
        self.assertIsNone(parse_square('b6x'))

    def test_invalid_characters(self):
        self.assertIsNone(parse_square('z9'))
        self.assertIsNone(parse_square('a10'))
        self.assertIsNone(parse_square('A'))
        self.assertIsNone(parse_square('i1'))
        self.assertIsNone(parse_square('a0'))


class TestInitBoard(unittest.TestCase):
    def test_empty_8x8(self):
        board = init_board()
        self.assertEqual(len(board), 8)
        for row in board:
            self.assertEqual(len(row), 8)
            self.assertTrue(all(cell == '.' for cell in row))


class TestTryMove(unittest.TestCase):
    def _empty_board(self):
        return [['.' for _ in range(8)] for _ in range(8)]

    def test_no_piece_source(self):
        board = self._empty_board()
        self.assertFalse(try_move(board, 'b6', 'a5', 'b'))

    def test_wrong_player(self):
        board = self._empty_board()
        board[2][1] = 'b'
        self.assertFalse(try_move(board, 'b6', 'a5', 'r'))

    def test_dest_occupied(self):
        board = self._empty_board()
        board[2][1] = 'b'
        board[3][0] = 'b'  # destination 'a5' occupied
        self.assertFalse(try_move(board, 'b6', 'a5', 'b'))

    def test_not_diagonal(self):
        board = self._empty_board()
        board[2][1] = 'b'
        self.assertFalse(try_move(board, 'b6', 'c4', 'b'))

    def test_non_diagonal_to_empty(self):
        board = self._empty_board()
        board[2][1] = 'b'
        self.assertFalse(try_move(board, 'b6', 'a4', 'b'))

    def test_same_cell(self):
        board = self._empty_board()
        board[2][1] = 'b'
        self.assertFalse(try_move(board, 'b6', 'b6', 'b'))

    def test_valid_move(self):
        board = self._empty_board()
        board[2][1] = 'b'
        result = try_move(board, 'b6', 'a5', 'b')
        self.assertTrue(result)
        # 'b6' -> row 2, col 1; 'a5' -> row 3, col 0
        self.assertEqual(board[3][0], 'b')
        self.assertEqual(board[2][1], '.')


class TestParseSquareEdgeCases(unittest.TestCase):
    def test_non_string_input(self):
        self.assertIsNone(parse_square(123))

    def test_invalid_column_char(self):
        self.assertIsNone(parse_square('z9'))

    def test_row_out_of_range_rank(self):
        self.assertIsNone(parse_square('a10'))

    def test_case_insensitive_spaces(self):
        self.assertEqual(parse_square(' b6 '), (2, 1))


class TestInitialBoardLayout(unittest.TestCase):
    def test_initial_setup_black_red(self):
        board = starting_board()
        # Count pieces and verify counts
        black_pieces = sum(cell == 'b' for row in board for cell in row)
        red_pieces = sum(cell == 'r' for row in board for cell in row)
        self.assertEqual(black_pieces, 12)
        self.assertEqual(red_pieces, 12)
        total_pieces = black_pieces + red_pieces
        self.assertEqual(total_pieces, 24)
        
        # Verify middle rows (3-4) are completely empty
        for i in range(3, 5):
            for j in range(BOARD_SIZE):
                self.assertEqual(board[i][j], '.', f"Row {i} should be empty")
        
        # Verify even parity cells (where row+col is even) are empty everywhere
        for i in range(BOARD_SIZE):
            for j in range(BOARD_SIZE):
                if (i + j) % 2 == 0:  # even parity
                    self.assertEqual(board[i][j], '.', 
                                   f"Cell ({i},{j}) with even parity should be empty")
                
        # Verify odd parity cells have correct pieces
        for i in range(BOARD_SIZE):
            for j in range(BOARD_SIZE):
                if (i + j) % 2 == 1:  # odd parity
                    if i < 3:
                        self.assertEqual(board[i][j], 'b')
                    elif i > 4:
                        self.assertEqual(board[i][j], 'r')
                    else:
                        self.assertEqual(board[i][j], '.')


class TestInvalidMoveFormat(unittest.TestCase):
    def test_invalid_move_format(self):
        board = [['.' for _ in range(8)] for _ in range(8)]
        result = try_move(board, 'ab', 'cd', 'b')
        self.assertFalse(result)

    def test_malformed_squares(self):
        board = [['.' for _ in range(8)] for _ in range(8)]
        board[2][1] = 'b'
        # Malformed source/destination should not touch the board.
        result = try_move(board, 'zz', 'a5', 'b')
        self.assertFalse(result)
        self.assertEqual(board[2][1], 'b')
        result = try_move(board, 'b6', 'zz', 'b')
        self.assertFalse(result)
        self.assertEqual(board[2][1], 'b')
        result = try_move(board, 'i1', 'a5', 'b')
        self.assertFalse(result)
        result = try_move(board, 'b6', 'a0', 'b')
        self.assertFalse(result)

    def test_board_unchanged_on_failed_move(self):
        board = [['.' for _ in range(8)] for _ in range(8)]
        board[2][1] = 'b'
        original = [row[:] for row in board]
        try_move(board, 'b6', 'a4', 'b')  # not diagonal
        try_move(board, 'b6', 'b7', 'r')  # wrong player
        self.assertEqual(board, original)


class TestDirectionAndMoveTypes(unittest.TestCase):
    def test_backward_move_allowed(self):
        board = [['.' for _ in range(8)] for _ in range(8)]
        board[2][1] = 'b'
        self.assertTrue(try_move(board, 'b6', 'a5', 'b'))

    def test_forward_move_allowed(self):
        board = [['.' for _ in range(8)] for _ in range(8)]
        board[3][0] = 'r'
        self.assertTrue(try_move(board, 'a5', 'b6', 'r'))


if __name__ == '__main__':
    unittest.main()
