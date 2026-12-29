"""
Extra check: do our Landsat greenness and albedo agree with another satellite?

Sentinel-2 passed over Ahmedabad within two days of three of our Landsat passes,
and its files are already corrected for haze by the European Space Agency. If the
two satellites agree, we can trust the simple method in heat/landsat.py.

We also test the classic haze trick ("dark object subtraction": the darkest spot
should be black, so subtract its brightness everywhere).

    python extras/check_with_sentinel2.py
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import settings
from heat import landsat
from heat.grid import make_grid, read_on_grid

SENTINEL = "/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/43/Q/BF"

# (Landsat pass, Sentinel-2 pass)
PAIRS = [
    ("LC08_L1TP_149044_20190503_20190508_01_T1", "2019/5/S2A_43QBF_20190503_0_L2A"),
    ("LC08_L1TP_148044_20190512_20190521_01_T1", "2019/5/S2A_43QBF_20190513_0_L2A"),
    ("LC08_L1TP_148044_20200514_20200527_01_T1", "2020/5/S2B_43QBF_20200512_0_L2A"),
]
# Landsat band number: the Sentinel-2 band that sees almost the same colour.
SAME_COLOUR = {2: "B02", 4: "B04", 5: "B08", 6: "B11", 7: "B12"}


def remove_haze(band):
    darkest = np.nanpercentile(band, 0.1)
    return band - max(darkest - 0.01, 0)


def main():
    grid = make_grid(settings.CITIES["ahmedabad"])
    rows = []
    for landsat_name, sentinel_name in PAIRS:
        details = landsat.read_details(landsat_name)
        ours = {b: landsat.reflectance(landsat_name, details, b, grid) for b in SAME_COLOUR}
        theirs = {b: read_on_grid(f"{SENTINEL}/{sentinel_name}/{name}.tif", grid, nodata=0) / 10_000
                  for b, name in SAME_COLOUR.items()}
        for method, bands in [("as used", ours),
                              ("haze subtracted", {b: remove_haze(v) for b, v in ours.items()})]:
            for quantity, formula in [
                    ("albedo", landsat.total_albedo),
                    ("ndvi", lambda x: landsat.vegetation_index(x[4], x[5])),
                    ("wetness", lambda x: landsat.wetness_index(x[5], x[6]))]:
                gap = formula(bands) - formula(theirs)
                rows.append({"date": details["DATE_ACQUIRED"], "quantity": quantity, "method": method,
                             "average_gap": np.nanmean(gap), "typical_gap": np.sqrt(np.nanmean(gap**2))})
    table = pd.DataFrame(rows).pivot_table(index=["quantity", "date"], columns="method",
                                           values=["average_gap", "typical_gap"])
    print(table.round(3).to_string())


if __name__ == "__main__":
    main()
