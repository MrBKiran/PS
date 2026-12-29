"""
Choosing the best plan for a fixed amount of money.

For every hotspot cell we may pick ONE idea or do nothing. There are far too many
combinations to try them all, but this is a classic puzzle (the "knapsack
problem") and scipy has a solver that finds the best answer.
"""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

import settings


def benefit(result, layers):
    """
    How much good an idea does in each cell: degrees of cooling times people.

    Old people and small children suffer most from heat, so they count twice.
    Where an idea cools by less than half a degree it is not worth sending a crew.
    """
    noticeable = (result["surface"] < -0.5) | (result["street"] < -0.5)
    cooling = -(settings.SURFACE_COUNTS * result["surface"] + settings.STREET_COUNTS * result["street"])
    people = layers["people"] + layers["elderly"] + layers["small_children"]
    return np.where(noticeable, np.clip(cooling, 0, None) * people, 0)


def best_plan(benefits, costs, budget):
    """
    benefits, costs   tables with one row per cell and one column per idea
    budget            rupees
    Returns the number of the chosen idea for each cell, or -1 for "do nothing".
    """
    cells, ideas = benefits.shape
    choices = cells * ideas
    # Rule 1: at most one idea per cell. One row per cell, with a 1 for each of its ideas.
    one_each = coo_matrix((np.ones(choices), (np.repeat(np.arange(cells), ideas), np.arange(choices))))
    # Rule 2: the whole plan must stay within the budget (in units of the budget).
    affordable = (costs.ravel() / budget)[None, :]

    answer = milp(
        c=-benefits.ravel() / benefits.max(),       # the solver minimises, so we flip the sign
        constraints=[LinearConstraint(one_each, ub=1), LinearConstraint(affordable, ub=1)],
        integrality=np.ones(choices),               # yes or no, never "half a pond"
        bounds=Bounds(0, 1),
        options={"mip_rel_gap": 0.001, "time_limit": 60},   # within 0.1 % of perfect is fine
    )
    picked = (answer.x.reshape(cells, ideas) > 0.5) & (benefits > 0)
    return np.where(picked.any(axis=1), picked.argmax(axis=1), -1)


def first_come_plan(benefits, costs, budget, idea, order):
    """A simple rule to compare with: use one idea, cell by cell, until the money is gone."""
    spent = np.cumsum(costs[order, idea])
    choice = np.full(len(costs), -1)
    choice[order[spent <= budget]] = idea
    return choice


def total(values, choice):
    """Add up a table (benefit or cost) over the chosen ideas."""
    chosen = choice >= 0
    return values[chosen, choice[chosen]].sum()
