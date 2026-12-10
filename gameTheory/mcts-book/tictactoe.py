"""Tic-Tac-Toe, written with the interface of game.py (keep this file next to the notebooks).

Cells are numbered
    0 | 1 | 2
    3 | 4 | 5
    6 | 7 | 8
"""
from game import GameState

LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8),      # rows
         (0, 3, 6), (1, 4, 7), (2, 5, 8),      # columns
         (0, 4, 8), (2, 4, 6)]                 # diagonals


class TicTacToe(GameState):
    """A Tic-Tac-Toe position.

    Attributes:
        board   : string of 9 characters, 'X', 'O' or ' '
        to_play : 'X' or 'O' (X starts)
    """

    players = ("X", "O")

    def __init__(self, board=" " * 9, to_play="X"):
        super().__init__(to_play)
        self.board = board

    @staticmethod
    def from_rows(rows, to_play):
        """Build a position from 3 strings ('.' or ' ' = empty), e.g.
        TicTacToe.from_rows(["XX.", "OO.", "..."], "X")."""
        return TicTacToe("".join(r.replace(".", " ") for r in rows), to_play)

    def moves(self):
        if self.winner() is not None:
            return []
        return [i for i, c in enumerate(self.board) if c == " "]

    def play(self, move):
        board = self.board[:move] + self.to_play + self.board[move + 1:]
        return TicTacToe(board, self.other(self.to_play))

    def winner(self):
        for a, b, c in LINES:
            if self.board[a] != " " and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        if " " not in self.board:
            return "draw"
        return None

    def key(self):
        return self.board + self.to_play

    def __str__(self):
        cells = [c if c != " " else str(i) for i, c in enumerate(self.board)]
        rows = [" " + " | ".join(cells[r * 3:r * 3 + 3]) for r in range(3)]
        #remove the first space in the first row
        rows[0] = rows[0][1:]
        return "\n---+---+---\n".join(rows)

    def __repr__(self):
        return f"TicTacToe({self.board!r}, {self.to_play!r})"
