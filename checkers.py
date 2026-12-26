#!/usr/bin/env python3
import sys

def init_board():
    return [['.' for _ in range(8)] for _ in range(8)]

def print_board(board):
    print("  a b c d e f g h")
    for i, row in enumerate(board):
        print(f"{8-i} " + " ".join(row) + f" {8-i}")
    print("  a b c d e f g h")

def get_move(player):
    while True:
        try:
            move = input(f"Player {player} move (e.g., b6-a5): ").strip()
            src, dst = move.split('-')
            return src, dst
        except Exception:
            print("Invalid format, try again.")

def make_move(board, src, dst):
    sr, sc = ord(src[0]) - ord('a'), int(src[1]) - 1
    dr, dc = ord(dst[0]) - ord('a'), int(dst[1]) - 1
    piece = board[sr][sc]
    if piece == '.':
        print("No piece at source")
        return False
    board[dr][dc] = piece
    board[sr][sc] = '.'
    return True

def main():
    board = init_board()
    for i in range(8):
        for j in range(8):
            if (i + j) % 2 == 1:
                if i < 3:
                    board[i][j] = 'b'
                elif i > 4:
                    board[i][j] = 'r'
    player = 'b'
    while True:
        print_board(board)
        src, dst = get_move(player)
        if not make_move(board, src, dst):
            continue
        player = 'r' if player == 'b' else 'b'

if __name__ == "__main__":
    main()