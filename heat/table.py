"""
Turn the maps into one big table that a model can learn from.

Each row is one cell on one day. Each column is something we know about it.
"""

import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter

# What the model may look at, sorted into the drivers of heat we want to compare.
DRIVERS = {
    "Dry or damp surface": ["wetness"],
    "Vegetation": ["ndvi", "trees", "green_nearby"],
    "Buildings and roads": ["roofs", "building_height", "roads", "built", "industrial",
                            "roofs_nearby"],
    "Other land cover": ["crops", "grass_shrub", "bare", "water", "water_nearby"],
    "Reflectivity": ["albedo"],
}
FEATURES = [name for names in DRIVERS.values() for name in names]

# The same for the whole city on one day, so it cannot tell places apart.
# The physics formula and the "feels like" index use it.
WEATHER = ["air_temp", "vapour", "wind", "solar", "direct_solar", "sky_heat",
           "sun_height", "era5_surface_temp"]

NEARBY = 5   # "nearby" means the 500 m x 500 m square around a cell


def average_nearby(values):
    """Average of the square around each cell. A park also cools its neighbours."""
    known = np.isfinite(values).astype(float)
    total = uniform_filter(np.nan_to_num(values).astype(float), NEARBY, mode="nearest")
    return total / np.maximum(uniform_filter(known, NEARBY, mode="nearest"), 0.04)


def one_day(scene, city_layers, weather_row):
    """All the inputs for one satellite pass, as maps (name -> 2-D array or number)."""
    maps = dict(city_layers)
    maps.update(scene)
    maps["green_nearby"] = average_nearby(scene["ndvi"])
    maps["roofs_nearby"] = average_nearby(city_layers["roofs"])
    maps["water_nearby"] = average_nearby(city_layers["water"])
    for name in WEATHER:
        maps[name] = float(weather_row[name])
    return maps


def to_rows(maps, date):
    """
    Flatten the maps of one day into table rows. We leave out cloudy cells, and
    open sea with only water around it, because nobody lives there and its cool
    surface would make every place in Mumbai or Chennai look hot.
    """
    shape = maps["surface_temp"].shape
    clear = np.isfinite(maps["surface_temp"]) & (maps["water_nearby"] < 0.99)
    row, col = np.nonzero(clear)
    columns = {name: np.broadcast_to(values, shape)[clear] for name, values in maps.items()}
    return pd.DataFrame({"date": date, "row": row, "col": col, **columns})


def build_table(scenes, city_layers, weather):
    """Rows for all passes stacked on top of each other."""
    weather = weather.set_index("date")
    return pd.concat(
        [to_rows(one_day(scene, city_layers, weather.loc[date]), date)
         for date, scene in scenes.items()],
        ignore_index=True)
