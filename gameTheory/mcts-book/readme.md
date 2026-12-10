# Thinking ahead at random: Monte-Carlo Tree Search for games

How can a program play well at a game it knows nothing about, except the rules? 
Minimax explores the whole tree of the game, or needs an evaluation function written by an expert when the tree is too big. 
**Monte-Carlo Tree Search** (MCTS) needs neither: it judges the moves by playing **random games**, and grows, step by step, a tree that focuses on the moves worth studying. 
It is the method that made programs strong at Go (AlphaGo combines it with neural networks).

> *Can random games tell me which move is good?*

This book answers the question on games. 
We use Tic-Tac-Toe: small enough to be solved exactly, so that we can check, position by position, whether the Monte-Carlo players choose the right move.

## From perfect tree to random game

| Chapter | Question | What you do |
|---|---|---|
| 1. Tic-Tac-Toe as a tree | How big is the game? What is the right move? | count the games and the positions; write minimax (negamax with memory); build a benchmark of positions |
| 2. Judging a move by playing at random | Are random games enough to choose a move? | write the simulations and flat Monte-Carlo; find the positions where it is wrong even with infinitely many simulations |
| 3. Growing a tree: UCT | How can the opponent become clever inside the simulations? | write the four steps of MCTS with UCB; look inside the tree |
| 4. How strong, how fast? | How to measure and tune MCTS? | compare at equal budget; tune the exploration constant; play against random and perfect players |
| 5. Other games | Adapotation to other games | *just apply to other games, and **play !*** |

## How to work

- Read the books in order: each one relies on the previous ones.
- Exercises need **between 3 to 12 lines max** of code.
- After each experiment, a **Reading** paragraph comments on the results obtained with the given seeds. Sometimes, it is up to you to write the comments.

## The files

| File | Content | Depends on the game? |
|---|---|---|
| `game.py` | the interface of a game: `to_play`, `moves()`, `play(move)`, `winner()`, `key()`; the function `reward` | no |
| `tictactoe.py` | Tic-Tac-Toe written with this interface | yes |
| `mcts_tools.py` | the class `Node` (data of a node of the tree), random and human players, `play_game`, `match`, display functions | no |
| `mnk_game.py` | the generic class `MNKGame` to develop you own game based on boards lilke TicTacToe, Connect-Four | yes |

The algorithms themselves (minimax, flat Monte-Carlo, the four steps of MCTS) are written by you in the notebooks. 


## Running the book

- `pip install -r requirements.txt`, or just be sure to have numpy and matplotlib libraries
-  then `jupyter book start` (or Visual Studio, or Collab). 
- Keep `game.py`, `tictactoe.py`, `mcts_tools.py` and `mnk_game.py`next to the notebooks.

