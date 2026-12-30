"""
Step 5: what would each cooling idea do?

    python step5_test_cooling.py
"""

import joblib
import numpy as np
import pandas as pd

from heat import cooling, files, maps
from heat.grid import load_layers

CRORE = 1e7


def summary(results, area):
    """One row per idea, averaged over the hotspot cells."""
    rows = []
    for name, maps_of_idea in results.items():
        surface = maps_of_idea["surface"][area]
        street = maps_of_idea["street"][area]
        cost = maps_of_idea["cost"][area]
        rows.append({
            "idea": name,
            "surface_cooling_c": -surface.mean(),
            "physics_alone_c": -maps_of_idea["surface_physics"][area].mean(),
            "best_tenth_of_cells_c": -np.percentile(surface, 10),
            "street_cooling_c": -street.mean(),
            "cost_crore": cost.sum() / CRORE,
            "lakh_per_hectare": cost.mean() / 1e5,
            "surface_c_per_10_lakh_per_ha": -surface.mean() / (cost.mean() / 1e6),
        })
    return pd.DataFrame(rows).sort_values("surface_cooling_c", ascending=False)


def main():
    city = files.city()
    layers = files.load_city_layers()
    model = joblib.load(files.output_path("model.joblib"))
    before = cooling.typical_day(files.load_scenes(), layers, files.load_weather())
    hotspots = load_layers(files.output_path("heat_maps.tif"))["hotspot_number"] > 0

    results = {name: cooling.try_idea(model, before, actions)
               for name, actions in cooling.IDEAS.items()}
    table = summary(results, hotspots)
    table.round(3).to_csv(files.output_path("cooling_ideas.csv"), index=False)

    print(f"If each idea were used in all {hotspots.sum():,} hectares of hotspots:\n")
    print(table.round(2).to_string(index=False))

    files.remember(ideas={row.idea: {"surface": round(row.surface_cooling_c, 2),
                                     "street": round(row.street_cooling_c, 2)}
                          for row in table.itertuples()})
    maps.bar_pairs(
        table["idea"], table["surface_cooling_c"], table["street_cooling_c"],
        ["Surface seen from above", "Felt by a person in the street"],
        f"Cooling in {city['name']}'s hotspots, by idea", "Degrees cooler (°C)",
        "Average over all hotspot cells on a typical hot-season morning. "
        "Model estimates, not measurements.",
        files.output_path("6_cooling_ideas.png"))


if __name__ == "__main__":
    main()
