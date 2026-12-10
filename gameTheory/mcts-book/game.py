"""The interface that every game of the book follows (keep this file next to the notebooks).

MCTS only needs four things from a game (see the slides, "Adapting the method"):
    - who must play             -> state.to_play
    - the legal moves           -> state.moves()
    - the state after a move    -> state.play(move)   (returns a NEW state)
    - is it over, who won       -> state.winner()     ('draw', a player, or None)

Tic-Tac-Toe (tictactoe.py) is the first game written this way; the next games of the book
(Connect Four, ...) follow the same interface, so the MCTS code of the notebooks is reused unchanged.

Contents:
    GameState : base class of a position (to be subclassed by each game)
    reward    : reward of a finished game for one player (1 win, 0.5 draw, 0 loss)
"""


class GameState:
    """A position of a two-player game, with alternate moves and no chance.

    This class is not used directly: each game writes a subclass (e.g. `TicTacToe`) that
    defines `players` and the four methods `moves`, `play`, `winner` and `key`.
    A state is never modified after its creation: playing a move creates a NEW state.

    Class attribute:
        players (tuple): the two players, e.g. ("X", "O"). players[0] plays first.
                         The default value ("P1", "P2") is replaced by each game.

    Instance attribute:
        to_play: the player who must play in this position (one of `players`).
    """

    players = ("P1", "P2")

    def __init__(self, to_play):
        """Create a position where `to_play` must play.

        Args:
            to_play: the player who must play (one of `players`).
                     The subclass stores the rest of the position (board, ...) itself.
        """
        self.to_play = to_play

    # ------------------------------------------------ to be written by each game
    def moves(self):
        """Legal moves of the player `to_play`.

        Returns:
            list: the legal moves (their type depends on the game: a cell number for
            Tic-Tac-Toe, a column for Connect Four...). Empty list if the game is over.
        """
        raise NotImplementedError

    def play(self, move):
        """Position after `move` played by `to_play`.

        Args:
            move: a legal move (an element of `self.moves()`).

        Returns:
            GameState: a NEW state, where the opponent must play.
            The current state is NOT modified.
        """
        raise NotImplementedError

    def winner(self):
        """Result of the game in this position.

        Returns:
            - a player (an element of `players`) if he has won,
            - the string 'draw' if the game is over without winner,
            - None if the game is not over.
        """
        raise NotImplementedError

    def key(self):
        """Identifier of the position, used as a dictionary key (e.g. in `memo` for minimax).

        Two states have the same key if and only if they are the same position
        (same board AND same player to play), whatever the moves that led to them.

        Returns:
            a hashable value (for Tic-Tac-Toe: a string, board + player to play).
        """
        raise NotImplementedError

    # ------------------------------------------------ common to all games
    def other(self, player):
        """Opponent of `player`.

        Args:
            player: one of the two players of `players`.

        Returns:
            the other player.
        """
        return self.players[1] if player == self.players[0] else self.players[0]

    def is_over(self):
        """Is the game over in this position?

        Returns:
            bool: True if there is a winner or a draw (i.e. `winner()` is not None).
        """
        return self.winner() is not None


def reward(winner, player):
    """Reward of a finished game, seen by `player`.

    Used by the simulations (flat Monte-Carlo, MCTS) to turn a result into a number.

    Args:
        winner: the result of the game, as returned by `state.winner()`:
                a player or 'draw' (not None: the game must be over).
        player: the player whose reward is computed.

    Returns:
        float: 1.0 if `player` has won, 0.5 for a draw, 0.0 if he has lost.
    """
    if winner == player:
        return 1.0
    if winner == "draw":
        return 0.5
    return 0.0
