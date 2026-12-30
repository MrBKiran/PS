"""
Step 7: put the cities side by side.

Reads what steps 2 to 6 saved for each city and writes outputs/README.md (GitHub
shows it when you open the outputs folder), one picture and one table.

    python step7_compare_cities.py
"""

import json
import os

import numpy as np
import pandas as pd

import settings
from heat import files, maps
from heat.grid import load_layers, make_grid

OUTPUTS = os.path.join(files.HERE, "outputs")


def finished_cities():
    """The saved numbers of every city that has been through steps 2 to 6."""
    found = {}
    for city in settings.CITIES:
        path = os.path.join(OUTPUTS, city, "summary.json")
        if os.path.exists(path):
            with open(path) as file:
                numbers = json.load(file)
            if "plan_ha" in numbers:   # step 6 writes this last
                found[city] = numbers
    return found


# ------------------------------------------------------- how far to trust it

def trust_in_map(numbers):
    """Can we rely on WHERE the model says it is hot, in a year it never saw?"""
    explained, mornings = numbers["explained_test_year"], numbers["passes"]
    if explained >= 0.5 and mornings >= 20:
        return "good"
    return "fair" if explained >= 0.3 else "weak"


def real_changes(cities):
    """Every city's test with places that really changed (step 3), in one table."""
    tables = [pd.read_csv(os.path.join(OUTPUTS, city, "real_changes.csv")).assign(city=city)
              for city in cities]
    return pd.concat(tables)


def all_cities_together(changes):
    """One row per kind of change. Cities with more changed cells count for more."""
    rows = []
    for kind, group in changes.groupby("cells_that_became", sort=False):
        rows.append({"Cells that became": kind, "How many": f"{group['cells'].sum():,}",
                     **{label: f"{np.average(group[name], weights=group['cells']):+.2f} °C"
                        for label, name in [("Really changed by", "real"), ("Our model said", "model"),
                                            ("Learning only said", "learning_only")]}})
    return pd.DataFrame(rows)


def by_city(changes):
    """The same test for each city on its own."""
    rows = {}
    for row in changes.itertuples():
        name = settings.CITIES[row.city]["name"]
        rows.setdefault(name, {"City": name})[row.cells_that_became.capitalize()] = (
            f"{row.real:+.2f} / {row.model:+.2f} °C ({row.cells:,})")
    return pd.DataFrame(rows.values())


# ------------------------------------------------------------------ pictures

def draw_all(cities, path):
    """One small map per city, all with the same colours, so they can be compared."""
    figure, axes = maps.plt.subplots(2, 4, figsize=(15, 7.8))
    figure.subplots_adjust(hspace=0.14, wspace=0.08)
    for axis in axes.ravel():
        axis.axis("off")
    for axis, city in zip(axes.ravel(), cities):
        grid = make_grid(settings.CITIES[city])
        heat = load_layers(os.path.join(OUTPUTS, city, "heat_maps.tif"))
        axis.axis("on")
        axis.set_facecolor(maps.EMPTY)
        picture = axis.imshow(heat["surface_temp"], cmap=maps.HEAT, vmin=30, vmax=55,
                              interpolation="nearest")
        maps.outline(axis, heat["hotspot_number"] > 0, width=0.6)
        maps.tidy(axis, grid, settings.CITIES[city]["name"])
    bar = figure.colorbar(picture, ax=axes, fraction=0.015, pad=0.015, extend="both")
    bar.set_label("Average surface temperature on clear hot-season mornings (°C)")
    bar.outline.set_visible(False)
    figure.text(0.125, 0.05, "Black lines: heat hotspots, compared with the rest of the same city. "
                "The months differ by city, so compare patterns more than exact degrees.",
                fontsize=9, color=maps.SOFT_INK)
    maps.save(figure, path)


# ------------------------------------------------------------------ the page

def as_markdown(table):
    """A table in the format that GitHub turns into a real table."""
    lines = ["| " + " | ".join(table.columns) + " |", "|" + "---|" * len(table.columns)]
    lines += ["| " + " | ".join(str(value) for value in row) + " |" for row in table.to_numpy()]
    return "\n".join(lines)


def city_table(cities, columns):
    """One row per city. columns is {heading: function that turns the numbers into text}."""
    rows = []
    for city, numbers in cities.items():
        name = settings.CITIES[city]["name"]
        rows.append({"City": f"[{name}]({city})",
                     **{heading: text(numbers) for heading, text in columns.items()}})
    return as_markdown(pd.DataFrame(rows))


def rounded(people):
    return f"{round(people, -3):,.0f}"


HEAT = {
    "Season": lambda n: n["season"],
    "Whole city": lambda n: f"{n['city_surface_c']:.1f} °C",
    "Inside hotspots": lambda n: f"{n['hotspot_surface_c']:.1f} °C",
    "Hotspots": lambda n: f"{n['hotspots']:.0f} on {n['hotspot_ha']:,.0f} ha",
    "People living there": lambda n: rounded(n["hotspot_people"]),
    "Most people near": lambda n: ", ".join(n["biggest_hotspots"]),
}
CAUSES = {
    "Strongest driver": lambda n: list(n["drivers"])[0],
    "Second": lambda n: list(n["drivers"])[1],
    "Third": lambda n: list(n["drivers"])[2],
    "Factories against homes": lambda n: f"{n['factories_hotter_than_homes_c']:+.1f} °C",
    "Trees against homes": lambda n: f"{-n['trees_cooler_than_homes_c']:+.1f} °C",
}
PLANS = {
    "Treated": lambda n: f"{n['plan_ha']:,.0f} ha",
    "People living there": lambda n: rounded(n["plan_people"]),
    "What to do": lambda n: ", ".join(f"{name.lower()} {ha} ha" for name, ha in n["plan_mix"].items()),
    "Surface cooling": lambda n: f"{n['plan_surface_c']:.1f} °C",
    "Felt in the street": lambda n: f"{n['plan_street_c']:.1f} °C",
}
TRUST = {
    "Clear mornings": lambda n: f"{n['passes']:.0f}",
    "Of which in 2021": lambda n: f"{n['passes_in_test_year']:.0f}",
    "Typical miss": lambda n: f"{n['miss_test_year_c']:.1f} °C",
    "R²": lambda n: f"{n['explained_test_year']:.2f}",
    "Hotspots hot again": lambda n: f"{n['hotspots_hot_again']:.0%}",
    "Trust in the heat map": trust_in_map,
}


def main():
    cities = finished_cities()
    if not cities:
        raise SystemExit("No finished city found. Run run_all.py first.")
    draw_all(cities, os.path.join(OUTPUTS, "all_cities.png"))
    changes = real_changes(cities)
    together = all_cities_together(changes)

    page = f"""# {len(cities)} cities side by side

This page is written by `step7_compare_cities.py`. Click a city to open its maps and tables.

![Heat maps of all cities](all_cities.png)

## Where is it hot?

Surface temperature on clear mornings, {settings.YEARS[0]} to {settings.YEARS[-1]}. Every city is
measured in its own hot season, and hotspots stand out from the rest of the **same** city. So this
table does not say which city is the hottest in India.

{city_table(cities, HEAT)}

## What drives the heat?

The three kinds of information that the model misses most when we scramble them, for city cells.
The last two columns are plain satellite averages.

{city_table(cities, CAUSES)}

## What would Rs {settings.BUDGET_CRORE} crore do?

The same budget and the same prices everywhere. The cooling figures are estimates from the model,
not measurements.

{city_table(cities, PLANS)}

## How far can you trust each city?

Miss and R² are for city cells in {settings.TEST_YEAR}, in places and a year that the model never
saw. R² is 1 for a perfect answer and 0 for no skill. "Hotspots hot again" is the share of the
earlier years' hotspot area that is a hotspot in {settings.TEST_YEAR} too. A **good** heat map has
an R² of 0.5 or more and at least 20 clear mornings. **Fair** means an R² of 0.3 or more.

{city_table(cities, TRUST)}

### Do brighter places really cool down?

This matters most for the plans. We took city cells that changed between the first two and the last
two years, and compared them with the average city cell. All cities together:

{as_markdown(together)}

Brightness, which is what white roofs change, works roughly as the model says. Greenery cools less
than it says, so the plans above count only {settings.GREENERY_COUNTS:.0%} of the cooling from plants
and damp ground. Nothing here tests ponds.

City by city, as "real change / what our model said (number of cells)":

{as_markdown(by_city(changes))}
"""
    path = os.path.join(OUTPUTS, "README.md")
    with open(path, "w", encoding="utf-8") as file:
        file.write(page)
    print(page)


if __name__ == "__main__":
    main()
