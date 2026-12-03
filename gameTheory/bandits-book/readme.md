# Which route this morning? Multi-armed bandits, from the commute to MCTS

Every morning, a commuter drives to the campus and can take one of four routes.   
Each route has its own probability of arriving **on time**, and nobody knows these probabilities: the only way to learn about a route is to take it.

> *Should I take the route that has worked best so far, or try another one that might be better?*

This is the **exploration / exploitation dilemma** of the MCTS lecture, in its simplest form: the **multi-armed bandit**.   
You will learn to build, step by step, the commuters (the policies) that face it, measures them with the **regret**.

| Chapter | Question | What you do |
|---|---|---|
| 1. The commuter's dilemma | Why is it hard to choose a route? | measure the regret; write a greedy and an explore-then-commit commuter |
| 2. A little exploration every day | What if the commuter explores at random some mornings? | write ε-greedy, with a constant then a decreasing ε |
| 3. Optimism in the face of uncertainty | How to explore only where it is useful? | compute UCB scores, write UCB1 and UCB-Tuned, observe a logarithmic regret |
| 4. When the roads change | What if a route becomes better after a while? | see UCB fail, write discounted UCB |

## How to work

- Read each book in order: each one relies on the previous ones.
- Exercises need approx. **5 to 10 lines** of code. And some just ask form justified comments.
- The routes and their probabilities are written in `bandits.py`. 

## The model in one table

| Assumption | Value |
|---|---|
| routes | Motorway, Ring road, City centre, Tram + bike |
| probability of arriving on time (hidden) | 0.55, **0.70**, 0.45, 0.65 |
| reward of a morning | 1 if on time, 0 if late |
| one year | 200 working days |
| regret of a day | best probability − probability of the route taken |
| chapter 4 | from day 400, the city centre goes up to 0.85 (end of the roadworks) |

## Link with the lecture

| Lecture (MCTS slides) | Book |
|---|---|
| exploration vs. exploitation, regret | 1, 2 |
| UCB, $UCB(s_i) = \bar{X}_i + C\sqrt{2\ln N / n_i}$ | 3 |
| UCB-Tuned (variance of the rewards) | 3 |
| limitations of UCB: non-stationary rewards, discounted UCB | 4 |

## Running the book

- `pip install -r requirements.txt`, then `jupyter book start`. Keep `bandits.py` next to the notebooks.
- or be sure to have numpy, pandas and matplotlib libraries

