"""
Finding hotspots.

One hot cell can be bad luck: a parked truck, a noisy pixel. A hotspot is a
group of hot cells surrounded by other hot cells. The Getis-Ord Gi* statistic
measures exactly that. For each cell it asks:

    "Is the average of my neighbourhood higher than I would expect
     if the same values were scattered over the city at random?"

The answer is a z-score. Above 2.58 there is less than a 1 % chance that it is
just luck.
"""

import numpy as np
import pandas as pd
from scipy.ndimage import label, uniform_filter

NEIGHBOURHOOD = 5       # 5 x 5 cells, so 500 m x 500 m
CERTAIN = 2.58          # z-score for 99 % confidence
SMALLEST_HOTSPOT = 25   # cells (one cell is one hectare)


def city_cells(layers):
    """Where the city is: cells at least half built up. Farmland is left out."""
    return layers["built"] >= 0.5


def hotspot_score(values, inside):
    """Gi* z-score for every cell inside the city (NaN outside)."""
    use = inside & np.isfinite(values)
    x = np.where(use, values, 0)
    n, mean, spread = use.sum(), values[use].mean(), values[use].std()

    window = NEIGHBOURHOOD**2
    neighbours = np.rint(uniform_filter(use.astype(float), NEIGHBOURHOOD, mode="constant") * window)
    total = uniform_filter(x.astype(float), NEIGHBOURHOOD, mode="constant") * window

    expected = mean * neighbours
    wobble = spread * np.sqrt(np.clip(neighbours * (n - neighbours), 1, None) / (n - 1))
    return np.where(use, (total - expected) / wobble, np.nan)


def heat_stress_score(surface_temp, feels_like, inside):
    """
    A heat stress hotspot has to pass the test twice: the ground is hotter than
    in the rest of the city AND it feels hotter to a person standing there.
    So each cell gets the lower one of its two scores.
    """
    return np.minimum(hotspot_score(surface_temp, inside), hotspot_score(feels_like, inside))


def number_hotspots(score):
    """Give every connected hotspot its own number (0 means "not a hotspot")."""
    groups, count = label(np.nan_to_num(score) > CERTAIN)
    sizes = np.bincount(groups.ravel())
    too_small = np.isin(groups, np.flatnonzero(sizes < SMALLEST_HOTSPOT))
    return np.where(too_small, 0, groups)


def nearest_place(lon, lat, places):
    """Name of the closest neighbourhood on the map."""
    # One degree of longitude is shorter than one of latitude away from the equator.
    east = (places["lon"] - lon) * np.cos(np.radians(lat))
    north = places["lat"] - lat
    return places.loc[(east**2 + north**2).idxmin(), "name"]


def describe_hotspots(groups, feels_like, surface_temp, layers, places, grid):
    """One row per hotspot, the one with the most people first."""
    rows = []
    for number in np.unique(groups[groups > 0]):
        cells = groups == number
        row, col = np.argwhere(cells).mean(axis=0)
        # The middle of a curved shape can fall outside it, so use the closest real cell.
        inside = np.argwhere(cells)
        row, col = inside[((inside - [row, col])**2).sum(axis=1).argmin()]
        lon, lat = grid.cell_lonlat(row, col)
        rows.append({
            "near": nearest_place(lon[0], lat[0], places),
            "lat": lat[0],
            "lon": lon[0],
            "area_ha": int(cells.sum()),
            "feels_like_c": feels_like[cells].mean(),
            "surface_c": surface_temp[cells].mean(),
            "people": int(layers["people"][cells].sum()),
            "roof_share": layers["roofs"][cells].mean(),
            "tree_share": layers["trees"][cells].mean(),
            "industrial_share": layers["industrial"][cells].mean(),
            "number_on_map": int(number),
        })
    return pd.DataFrame(rows).sort_values("people", ascending=False).reset_index(drop=True)
