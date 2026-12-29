"""
The heat model: physics first, machine learning second.

We split the question "how hot is this cell on this day?" into two parts.

    1. WHERE is it hotter or cooler than the city's average that day?
       The physics formula gives a first answer. A machine learning model then
       learns what the formula still gets wrong.

    2. HOW HOT is the city as a whole that day?
       A straight line through ERA5's regional surface temperature. We only have
       a few dozen days to learn from, so anything fancier would just memorise them.

Part 1 is what matters for cooling plans, because planting trees or painting
roofs changes the differences between places, not the weather.
"""

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from heat import physics
from heat.table import FEATURES

# Rules the learning part must obey whatever the data seems to say:
# more trees, or more green or water close by, may never make a place hotter.
CAN_ONLY_COOL = ["trees", "green_nearby", "water_nearby"]

ROWS_TO_LEARN_FROM = 300_000   # plenty, and keeps training to a few seconds


def minus_day_average(values, dates):
    """Turn temperatures into "degrees above or below the city average that day"."""
    return values - values.groupby(dates).transform("mean")


def boosted_trees(rules=()):
    """Many small decision trees, each one fixing mistakes of the ones before it."""
    return HistGradientBoostingRegressor(
        max_iter=300, learning_rate=0.08, max_leaf_nodes=31,
        min_samples_leaf=200,       # no rule may rest on fewer than 200 cells
        l2_regularization=1.0, random_state=0,
        monotonic_cst=[-1 if name in rules else 0 for name in FEATURES],
    )


class HeatModel:
    def fit(self, table):
        rows = table.sample(min(len(table), ROWS_TO_LEARN_FROM), random_state=0)
        measured = rows["surface_temp"]

        # Physics has only seven numbers to find, so a small sample is enough.
        few = rows.head(40_000)
        self.physics_numbers = physics.fit(few, few["surface_temp"])

        # What does physics still get wrong about WHERE it is hot?
        missed = minus_day_average(measured - physics.predict(rows, self.physics_numbers),
                                   rows["date"])
        self.corrector = boosted_trees(CAN_ONLY_COOL).fit(rows[FEATURES], missed)

        # How hot is the whole city, given ERA5's temperature for the region?
        days = rows.groupby("date")[["era5_surface_temp", "surface_temp"]].mean()
        self.day_line = np.polyfit(days["era5_surface_temp"], days["surface_temp"], 1)
        return self

    def raw(self, table):
        """
        Physics plus correction. Differences between two calls are meaningful
        ("how much cooler if we plant trees?"), the level itself is not exact.
        """
        return (physics.predict(table, self.physics_numbers)
                + self.corrector.predict(table[FEATURES]))

    def where(self, table):
        """Part 1: degrees above or below the city average of that day."""
        return minus_day_average(self.raw(table), table["date"])

    def how_hot(self, table):
        """Part 2: the average temperature of the city that day."""
        slope, start = self.day_line
        return start + slope * table["era5_surface_temp"]

    def predict(self, table):
        """Surface temperature in Celsius."""
        return self.where(table) + self.how_hot(table)
