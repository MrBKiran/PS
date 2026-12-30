"""
Testing the model honestly.

A model that has seen the answers will always look good. So we only score it on
cells and days that it never saw while learning.

Neighbouring cells look almost the same. If we hid single random cells, the model
could just copy the answer from next door. So we hide whole 2 km x 2 km blocks.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

import settings
from heat import physics
from heat.model import ROWS_TO_LEARN_FROM, HeatModel, boosted_trees, minus_day_average
from heat.table import FEATURES

BLOCK = 20    # cells, so 2 km
GROUPS = 5    # the city is split into 5 groups of blocks


def block_groups(table):
    """Deal the 2 km blocks into 5 groups, like dealing cards."""
    blocks = (table["row"] // BLOCK) * 1000 + table["col"] // BLOCK
    unique = np.unique(blocks)
    group = np.random.default_rng(0).permutation(len(unique)) % GROUPS
    return blocks.map(dict(zip(unique, group)))


def answers_from_all_models(learn, test):
    """
    Train the heat model and three simpler ones, then let each answer "where is
    it hot?" for the test rows. If a simple model did just as well, we would not
    need the complicated one.
    """
    rows = learn.sample(min(len(learn), ROWS_TO_LEARN_FROM), random_state=0)
    goal = minus_day_average(rows["surface_temp"], rows["date"])
    line = LinearRegression().fit(rows[FEATURES], goal)
    trees = boosted_trees().fit(rows[FEATURES], goal)
    ours = HeatModel().fit(learn)

    def centred(values):
        return minus_day_average(pd.Series(np.asarray(values), test.index), test["date"])

    return pd.DataFrame({
        "same everywhere": 0.0,
        "straight lines": centred(line.predict(test[FEATURES])),
        "physics only": centred(physics.predict(test, ours.physics_numbers)),
        "learning only": centred(trees.predict(test[FEATURES])),
        "physics + learning": ours.where(test),
        "full temperature": ours.predict(test),
    }, index=test.index)


def take_exam(table):
    """
    Five rounds. In each round one group of blocks and the whole test year are
    hidden, the models learn from the rest, and then they answer for the hidden
    blocks. Every cell ends up with answers from models that never saw it.
    """
    group = block_groups(table)
    old_days = ~table["date"].str.startswith(str(settings.TEST_YEAR))
    rounds = []
    for number in range(GROUPS):
        hidden = group == number
        rounds.append(answers_from_all_models(table[~hidden & old_days], table[hidden]))
        print(f"  round {number + 1} of {GROUPS} done")
    return pd.concat(rounds).loc[table.index]


def score(guess, truth):
    """
    typical miss: root mean square error in degrees C
    explained:    R2, 1.0 is perfect and 0.0 is no better than "same everywhere"
    """
    miss = guess - truth
    return (np.sqrt((miss**2).mean()),
            1 - (miss**2).sum() / ((truth - truth.mean())**2).sum())


def report_card(table, answers):
    """
    Scores for every model on new places, and on new places in a new year.

    Each score is worked out twice: for the whole square, and for city cells
    only. The second is harder, because rivers and parks are easy to tell apart
    from houses, while one street is not so easy to tell from the next.
    """
    test_year = table["date"].str.startswith(str(settings.TEST_YEAR))
    in_city = table["built"] >= 0.5
    rows = []
    for exam, chosen in [("new places", ~test_year),
                         (f"new places in {settings.TEST_YEAR}", test_year)]:
        for name in answers.columns.drop("full temperature"):
            row = {"exam": exam, "model": name}
            for area, cells in [("everywhere", chosen), ("city", chosen & in_city)]:
                dates = table.loc[cells, "date"]
                guess = minus_day_average(answers.loc[cells, name], dates)
                truth = minus_day_average(table.loc[cells, "surface_temp"], dates)
                row[f"miss_{area}_c"], row[f"explained_{area}"] = score(guess, truth)
            rows.append(row)
    return pd.DataFrame(rows)


def day_exam(table):
    """
    How well can we tell how hot the whole city is on a day we have not seen?
    Leave out one day at a time and predict it from the others.
    """
    days = table.groupby("date")[["era5_surface_temp", "surface_temp"]].mean()
    misses, plain_misses = [], []
    for date in days.index:
        others, today = days.drop(date), days.loc[date]
        slope, start = np.polyfit(others["era5_surface_temp"], others["surface_temp"], 1)
        misses.append(start + slope * today["era5_surface_temp"] - today["surface_temp"])
        plain_misses.append(others["surface_temp"].mean() - today["surface_temp"])
    return np.sqrt(np.mean(np.square(misses))), np.sqrt(np.mean(np.square(plain_misses)))


def places_that_changed(table, answers):
    """
    The best test for a cooling plan: real changes.

    Between the first two years and the last two years some roofs were painted or
    replaced, and some plots were planted or built on. Did those places cool down or
    heat up as much as the model says? Every change is measured against the average
    city cell over the same time, so a hot or mild year does not matter.

    A field that dries out also gets brighter, and then it heats up. To see what
    brightness does by itself, "only brighter" and "only darker" leave out cells
    whose greenness or wetness changed as well.
    """
    names = ["albedo", "ndvi", "wetness", "real", "model", "learning_only"]
    info = table[["row", "col", "albedo", "ndvi", "wetness"]].assign(
        year=table["date"].str[:4].astype(int),
        real=minus_day_average(table["surface_temp"], table["date"]),
        model=answers["physics + learning"], learning_only=answers["learning only"],
    )[table["built"] >= 0.7]
    before = info[info["year"].isin(settings.YEARS[:2])].groupby(["row", "col"])[names].mean()
    after = info[info["year"].isin(settings.YEARS[-2:])].groupby(["row", "col"])[names].mean()
    change = (after - before).dropna()
    change -= change.mean()

    same_otherwise = (change["ndvi"].abs() < 0.03) & (change["wetness"].abs() < 0.03)
    rows = []
    for kind, chosen in [("only brighter", (change["albedo"] > 0.02) & same_otherwise),
                         ("only darker", (change["albedo"] < -0.02) & same_otherwise),
                         ("greener", change["ndvi"] > 0.05),
                         ("less green", change["ndvi"] < -0.05)]:
        rows.append({"cells_that_became": kind, "cells": int(chosen.sum()),
                     **change.loc[chosen, ["real", "model", "learning_only"]].mean()})
    return pd.DataFrame(rows)
