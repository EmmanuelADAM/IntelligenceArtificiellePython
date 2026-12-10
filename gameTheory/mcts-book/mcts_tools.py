"""Tools that do not depend on the game (keep this file next to the notebooks).

Everything here only uses the interface of game.py (to_play, players, moves(), play(), winner()),
so it works unchanged for every game of the book.

Contents:
    Node            : a node of the Monte-Carlo tree (the data only; the algorithm is written in the notebooks)
    players         : random_player, human_player
                      (a "player" is any function  state -> move)
    games, matches  : play_game, match
    display         : root_table, tree_profile, show_positions
"""
import random


class Node:
    """A node of the Monte-Carlo tree (same fields as in the slides, with explicit names).

    Each node corresponds to one position. Its children are the positions reached by one move.
    The node is a "bandit": its children are its arms, and the statistics of a child
    (nb_visits, sum_rewards) are used by UCB to choose which child to explore.

    Attributes:
        state         : the position of this node (a GameState).
        move          : the move that led from the parent to this node (None for the root).
        player        : the player who played `move`. The rewards stored in this node are
                        HIS rewards, so that a parent simply chooses the child with the best
                        mean (no min/max alternation as in minimax).
        parent        : the parent node (None for the root).
        children      : list of the child nodes already created (one per tried move).
        untried_moves : legal moves that have no child node yet. The node is
                        "fully expanded" when this list is empty.
        nb_visits     : number of simulations that went through this node (n_i in the slides).
        sum_rewards   : sum of the rewards of these simulations for `player`
                        (1 win, 0.5 draw, 0 loss); sum_rewards / nb_visits = mean (X-bar_i).
    """

    def __init__(self, state, move=None, parent=None):
        """Create a node with no child and no visit.

        Args:
            state : the position of the node.
            move  : the move played from the parent's position to reach `state`
                    (None for the root).
            parent: the parent node (None for the root). The node does NOT add itself
                    to parent.children: the caller does it (see `expand` in the notebooks).
        """
        self.state = state
        self.move = move
        self.player = state.other(state.to_play)    # the player who has just played
        self.parent = parent
        self.children = []
        self.untried_moves = list(state.moves())    # a copy: it is emptied by the expansions
        self.nb_visits = 0
        self.sum_rewards = 0.0

    def is_terminal(self):
        """Is the position of this node a finished game?

        Returns:
            bool: True if the game is over (a terminal node has no child and is never expanded).
        """
        return self.state.is_over()

    def is_fully_expanded(self):
        """Have all the legal moves of this node a child node?

        Returns:
            bool: True if `untried_moves` is empty (then the selection can go down to a child).
        """
        return len(self.untried_moves) == 0

    def mean(self):
        """Average reward of the simulations through this node, for `player` (X-bar in UCB).

        Returns:
            float: sum_rewards / nb_visits, or 0.0 if the node has never been visited.
        """
        return self.sum_rewards / self.nb_visits if self.nb_visits > 0 else 0.0

    def __repr__(self):
        """Short text used by print() and in the notebooks, e.g. Node(move=4, player=X, visits=12, mean=0.583)."""
        return f"Node(move={self.move}, player={self.player}, visits={self.nb_visits}, mean={self.mean():.3f})"


# ---------------------------------------------------------------- players
# A player is a function that receives a position and returns the move it chooses:
#     move = player(state)
# Any such function can be given to play_game and match (random_player, human_player,
# perfect_player, mcts_player(...) of the notebooks...).

def random_player(state):
    """Player that chooses uniformly at random among the legal moves.

    Args:
        state: a position that is not finished.

    Returns:
        one of state.moves(), chosen at random.
    """
    return random.choice(state.moves())


def human_player(state):
    """Player that asks its move on the keyboard (to play against the AI in Jupyter).

    The position is printed, then the move is asked until a legal one is typed.
    Works for the games whose moves are integers (Tic-Tac-Toe: cell number 0-8).

    Args:
        state: a position that is not finished.

    Returns:
        int: the legal move typed by the user.
    """
    print(state)
    move = None
    while move not in state.moves():
        try:
            move = int(input(f"Your move ({state.to_play}): "))
        except ValueError:      # not an integer: ask again
            pass
    return move


# ---------------------------------------------------------------- games and matches
def play_game(first, second, state, verbose=False):
    """Play one game until the end.

    Args:
        first  : the player (function state -> move) for state.players[0] (X at Tic-Tac-Toe).
        second : the player for state.players[1] (O at Tic-Tac-Toe).
        state  : the starting position (usually the empty board, e.g. TicTacToe()).
                 It is not modified.
        verbose: if True, print the position after each move.

    Returns:
        the winner: a player of state.players, or 'draw'.
    """
    while not state.is_over():
        player = first if state.to_play == state.players[0] else second
        state = state.play(player(state))
        if verbose:
            print(state, "\n")
    return state.winner()


def match(player_a, player_b, start, games=20, seed=0):
    """Play several games between two players, who start in turn.

    Game 0, 2, 4... : A plays first (players[0]), B second.
    Game 1, 3, 5... : B plays first, A second.
    So each player starts half of the games (the first player has an advantage).

    Args:
        player_a: first player (function state -> move).
        player_b: second player (function state -> move).
        start   : the starting position of every game (e.g. TicTacToe()).
        games   : number of games to play.
        seed    : seed of the random generator, set once at the start,
                  so that the same match gives the same results.

    Returns:
        dict: {'A': number of wins of A, 'draw': number of draws, 'B': number of wins of B}.
    """
    random.seed(seed)
    first, second = start.players
    score = {"A": 0, "draw": 0, "B": 0}
    for g in range(games):
        if g % 2 == 0:                                  # A starts
            w = play_game(player_a, player_b, start)
            score["A" if w == first else "B" if w == second else "draw"] += 1
        else:                                           # B starts
            w = play_game(player_b, player_a, start)
            score["A" if w == second else "B" if w == first else "draw"] += 1
    return score


# ---------------------------------------------------------------- display
def root_table(root, max_rows=12):
    """Statistics of the children of the root: the bandit played by the root.

    Args:
        root    : the root node, after a search (mcts / search).
        max_rows: maximum number of children shown.

    Returns:
        str: a table (to print) with one line per child, most visited first:
             the move, its number of visits, its mean reward for the player who chooses at the root.
    """
    rows = sorted(root.children, key=lambda c: -c.nb_visits)[:max_rows]
    lines = [f"{'move':>5} {'visits':>7} {'mean':>6}"]
    for c in rows:
        lines.append(f"{str(c.move):>5} {c.nb_visits:>7} {c.mean():>6.3f}")
    return "\n".join(lines)


def tree_profile(root):
    """Number of nodes of the tree at each depth (to see the shape of the tree).

    The tree is visited level by level: level 0 = [root], level 1 = its children, etc.

    Args:
        root: the root node of a Monte-Carlo tree.

    Returns:
        list of int: profile[d] = number of nodes at depth d (profile[0] = 1, the root).
                     sum(profile) is the total number of nodes; len(profile) - 1 the depth.
    """
    profile, level = [], [root]
    while level:
        profile.append(len(level))
        level = [child for node in level for child in node.children]
    return profile


def show_positions(states, titles=None):
    """Print several positions side by side.

    Works for any game whose str(state) is a text of several lines.

    Args:
        states: list of positions.
        titles: list of titles, one per position, printed above them (None: no title).

    Returns:
        None (the positions are printed).
    """
    titles = titles or [""] * len(states)
    blocks = [str(s).split("\n") for s in states]                  # the lines of each position
    width = max(len(line) for b in blocks for line in b) + 4         # width of a column
    print("".join(f"{t:<{width}}" for t in titles))
    for i in range(max(len(b) for b in blocks)):
        print("".join(f"{(b[i] if i < len(b) else ''):<{width}}" for b in blocks))
