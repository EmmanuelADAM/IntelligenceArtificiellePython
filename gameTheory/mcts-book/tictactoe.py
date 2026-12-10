"""Tic-Tac-Toe, written with the interface of game.py (keep this file next to the notebooks).

This file is the only one of the book that depends on the rules of Tic-Tac-Toe:
the algorithms of the notebooks (minimax, flat Monte-Carlo, MCTS) only call the methods
of the interface (to_play, moves(), play(), winner(), key()).

Cells are numbered from 0 to 8, row by row, from the top left corner:
    0 | 1 | 2
    3 | 4 | 5
    6 | 7 | 8
A move is the number of the cell where the player puts his mark.

Contents:
    LINES     : the 8 lines (3 cells each) that win the game
    TicTacToe : a position of the game (subclass of GameState)
"""
from game import GameState

# The 8 winning lines: each one is a triple of cell numbers.
# A player wins when his mark is on the 3 cells of one of these lines.
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8),      # rows
         (0, 3, 6), (1, 4, 7), (2, 5, 8),      # columns
         (0, 4, 8), (2, 4, 6)]                 # diagonals


class TicTacToe(GameState):
    """A Tic-Tac-Toe position: the 9 cells and the player who must play.

    A position is never modified: `play` returns a NEW position.

    Class attribute:
        players : ("X", "O"); X plays first.

    Instance attributes:
        board   : string of 9 characters, one per cell (index = cell number):
                  'X', 'O', or ' ' (space) for an empty cell.
                  Example: "XX OO    " = X in 0 and 1, O in 3 and 4, the others empty.
        to_play : 'X' or 'O', the player who must play in this position.
    """

    players = ("X", "O")

    def __init__(self, board=" " * 9, to_play="X"):
        """Create a position (by default: the empty board, X to play).

        Args:
            board   : string of 9 characters ('X', 'O' or ' '), the cells 0 to 8.
            to_play : the player who must play ('X' or 'O').
                      It is not checked against the board: the caller must give a coherent pair.
        """
        super().__init__(to_play)       # GameState stores to_play
        self.board = board

    @staticmethod
    def from_rows(rows, to_play):
        """Build a position from 3 strings, one per row, easier to read than a string of 9 cells.

        Example:
            TicTacToe.from_rows(["XX.",
                                 "OO.",
                                 "..."], "X")      # X to play, can win in 2

        Args:
            rows    : list of 3 strings of 3 characters ('X', 'O', and '.' or ' ' for an empty cell),
                      the top row first.
            to_play : the player who must play ('X' or 'O').

        Returns:
            TicTacToe: the position.
        """
        return TicTacToe("".join(r.replace(".", " ") for r in rows), to_play)

    def moves(self):
        """Legal moves of the player `to_play`.

        Returns:
            list of int: the numbers of the empty cells, in increasing order.
            Empty list if the game is over (a line is complete or the board is full):
            no move can be played after a win.
        """
        if self.winner() is not None:
            return []
        return [i for i, c in enumerate(self.board) if c == " "]

    def play(self, move):
        """Position after `to_play` puts his mark on the cell `move`.

        Args:
            move: number of an empty cell (an element of `self.moves()`; not checked).

        Returns:
            TicTacToe: a NEW position, with the mark added and the opponent to play.
            The current position is not modified (a string cannot be modified in Python:
            the new board is built from the part before the cell, the mark, and the part after).
        """
        board = self.board[:move] + self.to_play + self.board[move + 1:]
        return TicTacToe(board, self.other(self.to_play))

    def winner(self):
        """Result of the game in this position.

        The 8 lines of LINES are checked: a line is won if its 3 cells hold the same mark
        (and are not empty).

        Returns:
            - 'X' or 'O' if this player has a complete line,
            - 'draw' if no line is complete and the board is full,
            - None if the game is not over.
        """
        for a, b, c in LINES:
            if self.board[a] != " " and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        if " " not in self.board:
            return "draw"
        return None

    def key(self):
        """Identifier of the position, used as a dictionary key (`memo`, `seen`...).

        Returns:
            str: the 9 cells followed by the player to play, e.g. "XX OO    X".
            Two positions have the same key if and only if they have the same board and the
            same player to play, whatever the order of the moves that led to them.
        """
        return self.board + self.to_play

    def __str__(self):
        """The board as text, used by print(): the marks, and the number of each empty cell.

        Example (board "XX OO    "):
            X | X | 2
            ---+---+---
             O | O | 5
            ---+---+---
             6 | 7 | 8
        """
        cells = [c if c != " " else str(i) for i, c in enumerate(self.board)]   # mark or cell number
        rows = [" " + " | ".join(cells[r * 3:r * 3 + 3]) for r in range(3)]      # the 3 rows of text
        #remove the first space in the first row
        rows[0] = rows[0][1:]
        return "\n---+---+---\n".join(rows)

    def __repr__(self):
        """Text that rebuilds the position, used in lists and in the notebooks,
        e.g. TicTacToe('XX OO    ', 'X')."""
        return f"TicTacToe({self.board!r}, {self.to_play!r})"
