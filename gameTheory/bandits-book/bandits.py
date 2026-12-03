"""Model and helpers for the "Which route this morning?" Jupyter Book (keep this file next to the notebooks).

The model
---------
Every working day, a commuter drives to the campus and can take one of several routes.
Each route has its own (unknown) probability of arriving **on time**. The reward of a morning is

* 1 if the commuter arrives on time,
* 0 otherwise.

This is a **multi-armed bandit**: each route is an "arm" of a slot machine, with an unknown payout
probability. The commuter only learns about a route by taking it.

The true probabilities are in ON_TIME below. In the notebooks, the commuter does not know them:
only the helper functions (to compute the regret) are allowed to look at them.
"""
import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

np.set_printoptions(legacy="1.25")          # print numpy numbers as 3, not np.int64(3)

ROUTES = ["Motorway", "Ring road", "City centre", "Tram + bike"]
ON_TIME = [0.55, 0.70, 0.45, 0.65]          # true probability of arriving on time (hidden to the commuter)
YEAR = 200                                  # working days in one year


# ---------------------------------------------------------------- the world
class Commute:
    """The routes of the commuter. take(route) returns 1 (on time) or 0 (late)."""

    def __init__(self, on_time=ON_TIME, names=ROUTES, seed=None):
        self.on_time = list(on_time)                 # true probabilities (do not use them in a policy!)
        self.names = list(names)
        self.k = len(self.on_time)                   # number of routes
        self.rng = np.random.default_rng(seed)
        self.day = 0                                 # number of mornings already played

    def probabilities(self):
        """True probabilities of the current day (used only to compute the regret)."""
        return list(self.on_time)

    def take(self, route):
        """Drive along a route this morning: 1 if on time, 0 if late."""
        p = self.probabilities()[route]
        self.day += 1
        return int(self.rng.random() < p)


class RoadworksCommute(Commute):
    """Same routes, but from day `change_day` on, the probabilities become `after` (roadworks...)."""

    def __init__(self, on_time=ON_TIME, after=None, change_day=400, names=ROUTES, seed=None):
        super().__init__(on_time, names, seed)
        self.after = list(after) if after is not None else list(on_time)
        self.change_day = change_day

    def probabilities(self):
        if self.day < self.change_day:
            return list(self.on_time)
        return list(self.after)


# ---------------------------------------------------------------- the commuters (policies)
class Policy:
    """Base class of a commuter's policy. A policy only sees its own past trips.

    counts[i] : number of times route i was taken            (n_i in the slides)
    sums[i]   : number of on-time arrivals on route i         (sum of the rewards)
    t         : total number of trips so far                  (N in the slides)
    """
    name = "Policy"

    def __init__(self, k, seed=None):
        self.k = k
        self.counts = np.zeros(k, dtype=int)
        self.sums = np.zeros(k)
        self.t = 0
        self.rng = np.random.default_rng(seed)

    def means(self):
        """Average reward of each route (0 for a route never taken)."""
        means = np.zeros(self.k)
        for i in range(self.k):
            if self.counts[i] > 0:
                means[i] = self.sums[i] / self.counts[i]
        return means

    def choose(self):
        """Return the index of the route to take this morning."""
        raise NotImplementedError

    def update(self, route, reward):
        """Record the result of the morning."""
        self.counts[route] += 1
        self.sums[route] += reward
        self.t += 1


class Random(Policy):
    """Takes a route at random every morning: pure exploration."""
    name = "Random"

    def choose(self):
        return int(self.rng.integers(self.k))


class Always(Policy):
    """Always takes the same route: no exploration, no learning."""
    name = "Always"

    def __init__(self, k, route=0, seed=None):
        super().__init__(k, seed)
        self.route = route
        self.name = f"Always {route}"

    def choose(self):
        return self.route


def argmax_random(values, rng):
    """Index of the largest value; ties are broken at random."""
    values = np.asarray(values, dtype=float)
    best = np.flatnonzero(values == values.max())
    return int(rng.choice(best))


# ---------------------------------------------------------------- running and measuring
def run(policy, world, days):
    """Let `policy` commute for `days` mornings in `world`.

    Returns a DataFrame with one row per day: route chosen, reward, regret of the day.
    The regret of a day is (best probability of the day) - (probability of the chosen route):
    what the commuter loses, on average, by not taking the best route.
    """
    rows = []
    for day in range(days):
        p = world.probabilities()
        route = policy.choose()
        reward = world.take(route)
        policy.update(route, reward)
        rows.append({"day": day, "route": route, "reward": reward, "regret": max(p) - p[route]})
    return pd.DataFrame(rows).set_index("day")


def compare(policies, days=YEAR, runs=100, world=None, seed=0):
    """Average cumulative regret of several policies.

    policies : dict  name -> function k -> Policy   (e.g. {"Random": lambda k: Random(k)})
    world    : function seed -> Commute (default: Commute(seed=seed))
    Returns a DataFrame: one column per policy, one row per day, value = mean cumulative regret.
    """
    if world is None:
        world = lambda s: Commute(seed=s)
    curves = {}
    for name, make in policies.items():
        total = np.zeros(days)
        for r in range(runs):
            w = world(seed + r)
            pol = make(w.k)
            pol.rng = np.random.default_rng(10_000 + seed + r)
            total += run(pol, w, days)["regret"].cumsum().to_numpy()
        curves[name] = total / runs
    return pd.DataFrame(curves)


def plot_regret(curves, title="Average cumulative regret", logx=False, ax=None):
    """Draw the curves returned by compare()."""
    if ax is None:
        _, ax = plt.subplots(figsize=(8, 3.5))
    curves.plot(ax=ax, logx=logx)
    ax.set_xlabel("day")
    ax.set_ylabel("cumulative regret\n(lost on-time arrivals)")
    ax.set_title(title)
    ax.grid(alpha=0.3)
    return ax


def route_shares(history, window=50, names=ROUTES):
    """Share of each route in the last `window` days (for plots of the choices over time)."""
    onehot = pd.get_dummies(history["route"]).reindex(columns=range(len(names)), fill_value=0)
    onehot.columns = names
    return onehot.astype(float).rolling(window, min_periods=1).mean()


def summary(policy, names=ROUTES):
    """Table of what a policy has learnt: trips, on-time arrivals, average reward per route."""
    return pd.DataFrame({"trips": policy.counts,
                         "on time": policy.sums.astype(int),
                         "average": policy.means().round(3)}, index=names)
