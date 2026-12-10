"""Games of "k in a row", written with the interface of game.py (keep this file next to the notebooks).

One class gives a whole family of games (called m,n,k-games):
    MNKGame(3, 3, 3)                 Tic-Tac-Toe (same cell numbers as tictactoe.py)
    MNKGame(4, 4, 4)                 Tic-Tac-Toe 4x4, 4 in a row
    MNKGame(4, 4, 3)                 4x4 board, 3 in a row (much easier for X)
    MNKGame(6, 7, 4, gravity=True)   Connect Four: a move is a COLUMN, the piece falls to the bottom

The MCTS code of the notebooks only uses to_play, moves(), play(), winner() and key():
it works on all these games without any change.

Cells are numbered row by row, from the top left corner. For a 4x4 board:
     0 |  1 |  2 |  3
     4 |  5 |  6 |  7
     8 |  9 | 10 | 11
    12 | 13 | 14 | 15
"""
from game import GameState

DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]      # horizontal, vertical, two diagonals


class MNKGame(GameState):
    """A position of a "k in a row" game on a board of `rows` x `cols` cells.

    Attributes:
        rows, cols : size of the board.
        k          : number of pieces in a row needed to win.
        gravity    : False -> a move is a cell number (Tic-Tac-Toe-like);
                     True  -> a move is a column number, the piece falls to the lowest empty cell
                     (Connect-Four-like).
        board      : string of rows * cols characters, 'X', 'O' or ' ', row by row from the top.
        to_play    : 'X' or 'O' (X starts).
        last_cell  : index of the cell played by the last move (None for a position built
                     without a move: then the whole board is checked).
        result     : result of the game in this position, computed once at creation:
                     'X', 'O', 'draw', or None if the game is not over.
    """

    players = ("X", "O")

    def __init__(self, rows=3, cols=3, k=3, gravity=False, board=None, to_play="X", last_cell=None):
        """Create a position (by default: the empty board, X to play).

        Args:
            rows, cols : size of the board.
            k          : number of pieces in a row needed to win.
            gravity    : True for a Connect-Four-like game (moves are columns).
            board      : string of rows * cols characters ('X', 'O', ' '); None = empty board.
            to_play    : the player who must play.
            last_cell  : the cell of the last move, if known (only the lines through it are checked).
        """
        super().__init__(to_play)
        self.rows = rows
        self.cols = cols
        self.k = k
        self.gravity = gravity
        self.board = board if board is not None else " " * (rows * cols)
        self.last_cell = last_cell
        self.result = self.compute_result()

    @staticmethod
    def from_rows(rows, to_play, k, gravity=False):
        """Build a position from a list of strings, one per row ('.' or ' ' = empty).

        Example (Tic-Tac-Toe 4x4, X to play):
            MNKGame.from_rows(["XX..", "OO..", "....", "...."], "X", k=4)

        Args:
            rows    : list of strings, all of the same length (the top row first).
            to_play : the player who must play.
            k       : number of pieces in a row needed to win.
            gravity : True for a Connect-Four-like game.

        Returns:
            MNKGame: the position (its result is computed by checking the whole board).
        """
        board = "".join(r.replace(".", " ") for r in rows)
        return MNKGame(len(rows), len(rows[0]), k, gravity, board, to_play)

    # ------------------------------------------------ the interface of game.py
    def moves(self):
        """Legal moves: cell numbers, or column numbers if `gravity` (empty list if the game is over)."""
        if self.result is not None:
            return []
        if self.gravity:
            return [c for c in range(self.cols) if self.board[c] == " "]    # top cell of the column is free
        return [i for i, c in enumerate(self.board) if c == " "]

    def play(self, move):
        """New position after `move` (a cell, or a column if `gravity`); this position is not modified."""
        cell = self.landing_cell(move) if self.gravity else move
        board = self.board[:cell] + self.to_play + self.board[cell + 1:]
        return MNKGame(self.rows, self.cols, self.k, self.gravity, board, self.other(self.to_play), cell)

    def winner(self):
        """'X' or 'O' if one has k in a row, 'draw' if the board is full, None otherwise."""
        return self.result

    def key(self):
        """Board + player to play (the size and k are the same for all positions of one game)."""
        return self.board + self.to_play

    # ------------------------------------------------ helpers
    def landing_cell(self, column):
        """Cell where a piece played in `column` falls (gravity games): the lowest empty cell.

        Args:
            column: a column number with a free cell.

        Returns:
            int: the index of the cell.
        """
        for r in range(self.rows - 1, -1, -1):
            cell = r * self.cols + column
            if self.board[cell] == " ":
                return cell
        raise ValueError(f"column {column} is full")

    def line_length(self, cell, dr, dc):
        """Number of pieces in a row through `cell`, in the direction (dr, dc) and its opposite.

        Args:
            cell  : index of a non-empty cell.
            dr, dc: direction, one of DIRECTIONS.

        Returns:
            int: the length of the line of identical pieces containing `cell` (at least 1).
        """
        piece = self.board[cell]
        r0, c0 = divmod(cell, self.cols)
        length = 1
        for sign in (1, -1):
            r, c = r0 + sign * dr, c0 + sign * dc
            while 0 <= r < self.rows and 0 <= c < self.cols and self.board[r * self.cols + c] == piece:
                length += 1
                r, c = r + sign * dr, c + sign * dc
        return length

    def compute_result(self):
        """Result of the position: 'X', 'O', 'draw' or None (called once, by __init__).

        If `last_cell` is known, only the lines through it can be new: they are the only ones checked.
        Otherwise (position built by from_rows), every non-empty cell is checked.
        """
        cells = [self.last_cell] if self.last_cell is not None else \
            [i for i, c in enumerate(self.board) if c != " "]
        for cell in cells:
            for dr, dc in DIRECTIONS:
                if self.line_length(cell, dr, dc) >= self.k:
                    return self.board[cell]
        if " " not in self.board:
            return "draw"
        return None

    # ------------------------------------------------ display
    def __str__(self):
        """The board as text: cell numbers on the empty cells, or '.' and the column numbers (gravity)."""
        if self.gravity:
            lines = [" ".join(c if c != " " else "." for c in self.board[r * self.cols:(r + 1) * self.cols])
                     for r in range(self.rows)]
            lines.append(" ".join(str(c) for c in range(self.cols)))
            return "\n".join(lines)
        width = len(str(self.rows * self.cols - 1))
        cells = [(c if c != " " else str(i)).rjust(width) for i, c in enumerate(self.board)]
        rows = [" " + " | ".join(cells[r * self.cols:(r + 1) * self.cols]) for r in range(self.rows)]
        separator = "\n" + "+".join(["-" * (width + 2)] * self.cols) + "\n"
        return separator.join(rows)

    def __repr__(self):
        return (f"MNKGame({self.rows}, {self.cols}, {self.k}, gravity={self.gravity}, "
                f"board={self.board!r}, to_play={self.to_play!r})")
