"""
Step 6: the plan. What should be done, where, and how much cooler will it get?

    python step6_make_plan.py
"""

import joblib
import numpy as np
import pandas as pd

import settings
from heat import cooling, files, maps, plan
from heat.grid import load_layers, make_grid
from heat.hotspots import city_cells, nearest_place

CRORE = 1e7
NAMES = list(cooling.IDEAS)

# Each idea keeps its colour on every map.
COLOURS = {"White roofs": maps.BLUE, "White roofs and trees": maps.ORANGE, "Trees": maps.AQUA,
           "Ponds": "#6a4ce2", "Roof gardens": "#008a17", "Light roads": "#f2a600"}


def cool_the_city(model, before, choice_map):
    """
    Carry out the whole plan at once and ask the model again. This also catches
    the small extra cooling that treated cells give to their neighbours.
    """
    after, street_after = dict(before), dict(before)
    for number, actions in enumerate(cooling.IDEAS.values()):
        here = choice_map == number
        changed, _ = cooling.apply(actions, before)
        at_street = [a for a in actions if a not in cooling.UP_ON_THE_ROOF]
        street_changed, _ = cooling.apply(at_street, before) if at_street else (before, 0)
        for name in ["albedo", "ndvi", "wetness", "trees", "water"]:
            after[name] = np.where(here, changed[name], after[name])
            street_after[name] = np.where(here, street_changed[name], street_after[name])
    for city in (after, street_after):
        city["green_nearby"] = cooling.average_nearby(city["ndvi"])
        city["water_nearby"] = cooling.average_nearby(city["water"])

    surface = cooling.surface_change(model, before, after)
    physics_only = cooling.physics_change(model, before, after)
    street_after["surface_temp"] = (before["surface_temp"]
                                    + cooling.surface_change(model, before, street_after))
    street = cooling.heat_stress.feels_like(street_after) - cooling.heat_stress.feels_like(before)
    return surface, street, physics_only


def write_plan(choice_map, surface, street, costs, layers, places, grid):
    """One row per treated hectare, ready for a spreadsheet or a map program."""
    rows, cols = np.nonzero(choice_map >= 0)
    lon, lat = grid.cell_lonlat(rows, cols)
    table = pd.DataFrame({
        "lat": lat, "lon": lon,
        "near": [nearest_place(x, y, places) for x, y in zip(lon, lat)],
        "do": [NAMES[number] for number in choice_map[rows, cols]],
        "surface_cooling_c": -surface[rows, cols],
        "street_cooling_c": -street[rows, cols],
        "cost_lakh": costs[rows, cols] / 1e5,
        "people": layers["people"][rows, cols],
    })
    table.round(4).to_csv(files.output_path("plan.csv"), index=False)
    return table


def busiest_window(chosen, size=70):
    """The 7 km square that holds the most treated cells, for a close-up map."""
    # Running totals let us count the cells in any square with four look-ups.
    sums = np.pad(chosen.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    count = sums[size:, size:] - sums[:-size, size:] - sums[size:, :-size] + sums[:-size, :-size]
    top, left = np.unravel_index(count.argmax(), count.shape)
    return top, left, size


def draw_plan(choice_map, hotspots, inside, surface, city, grid, path):
    used = [(number, name, COLOURS[name]) for number, name in enumerate(NAMES)
            if (choice_map == number).any()]
    figure, axes = maps.new_map(
        f"Where to spend Rs {settings.BUDGET_CRORE} crore on cooling {city['name']}",
        "One cell is one hectare. Black lines: heat hotspots. Close-up: the 7 km square with the "
        "most work. Cooling figures are model estimates for a typical hot-season morning.", panels=2)
    city_only = -2   # any code that is not an idea
    codes = np.where((choice_map < 0) & inside, city_only, choice_map)
    maps.draw_kinds(axes[0], grid, codes, [(city_only, "City", maps.CITY_GREY)] + used,
                    title="What to do, close up", window=busiest_window(choice_map >= 0))
    maps.outline(axes[0], hotspots)
    maps.draw_values(axes[1], grid, np.where(choice_map >= 0, -surface, np.nan), maps.COOL,
                     "Surface cooling (°C)", low=0, title="How much cooler, whole city", behind=inside)
    maps.save(figure, path)


def main():
    city, grid = files.city(), make_grid(files.city())
    layers = files.load_city_layers()
    places = pd.read_csv(files.data_path("places.csv"))
    model = joblib.load(files.output_path("model.joblib"))
    before = cooling.typical_day(files.load_scenes(), layers, files.load_weather())
    hotspots = load_layers(files.output_path("heat_maps.tif"))["hotspot_number"] > 0

    # One row per hotspot cell, one column per idea.
    results = [cooling.try_idea(model, before, actions) for actions in cooling.IDEAS.values()]
    benefits = np.column_stack([plan.benefit(r, layers)[hotspots] for r in results])
    costs = np.column_stack([r["cost"][hotspots] for r in results])
    budget = settings.BUDGET_CRORE * CRORE

    choice = plan.best_plan(benefits, costs, budget)
    choice_map = np.full(grid.shape, -1)
    choice_map[hotspots] = choice

    # Would a simple rule have done just as well?
    hottest_first = np.argsort(-before["surface_temp"][hotspots])
    white, trees = NAMES.index("White roofs"), NAMES.index("Trees")
    rules = {
        "This plan": choice,
        "White roofs, hottest cells first": plan.first_come_plan(benefits, costs, budget, white, hottest_first),
        "Trees, hottest cells first": plan.first_come_plan(benefits, costs, budget, trees, hottest_first),
    }
    best = plan.total(benefits, choice)
    print(f"Same Rs {settings.BUDGET_CRORE} crore, spent in different ways "
          "(cooling that reaches people, this plan = 100):")
    for name, rule in rules.items():
        print(f"  {name:34s} {100 * plan.total(benefits, rule) / best:4.0f}")

    surface, street, physics_only = cool_the_city(model, before, choice_map)
    cost_map = np.zeros(grid.shape)
    for number, result in enumerate(results):
        cost_map = np.where(choice_map == number, result["cost"], cost_map)
    table = write_plan(choice_map, surface, street, cost_map, layers, places, grid)
    draw_plan(choice_map, hotspots, city_cells(layers), surface, city, grid, files.output_path("7_plan.png"))

    treated = choice_map >= 0
    print(f"\nThe plan treats {treated.sum():,} of {hotspots.sum():,} hotspot hectares, "
          f"where about {table['people'].sum():,.0f} people live, for Rs {cost_map.sum() / CRORE:.1f} crore.")
    print(f"  Surface temperature there: {-surface[treated].mean():.1f} C cooler on average, "
          f"up to {-surface[treated].min():.1f} C (physics alone says {-physics_only[treated].mean():.1f} C).")
    print(f"  Feels-like temperature in the street: {-street[treated].mean():.1f} C cooler on average.\n")
    by_idea = table.groupby("do").agg(
        hectares=("do", "size"), people=("people", "sum"), cost_crore=("cost_lakh", lambda c: c.sum() / 100),
        surface_cooling_c=("surface_cooling_c", "mean"), street_cooling_c=("street_cooling_c", "mean"))
    by_idea.round(3).to_csv(files.output_path("plan_summary.csv"))
    print(by_idea.round(2).to_string())
    files.remember(
        plan_ha=treated.sum(), plan_people=table["people"].sum(), plan_cost_crore=cost_map.sum() / CRORE,
        plan_surface_c=-surface[treated].mean(), plan_street_c=-street[treated].mean(),
        plan_mix={name: int(count) for name, count in table["do"].value_counts().items()},
        white_roofs_only=plan.total(benefits, rules["White roofs, hottest cells first"]) / best)
    by_place = table.groupby(["near", "do"]).agg(
        hectares=("do", "size"), people=("people", "sum"), surface_cooling_c=("surface_cooling_c", "mean"),
        cost_lakh=("cost_lakh", "sum")).sort_values("people", ascending=False).head(10)
    print("\nBiggest pieces of work:")
    print(by_place.round(1).to_string())

    budgets = [10, 25, 50, 75, 100, 150, 200]
    everything = benefits.max(axis=1).sum()
    reached = [100 * plan.total(benefits, plan.best_plan(benefits, costs, b * CRORE)) / everything
               for b in budgets]
    maps.line_chart(budgets, reached, "What more money buys", "Budget (Rs crore)",
                    "Share of all possible cooling reached (%)",
                    "100 % means the best idea in every hotspot cell, whatever it costs.",
                    files.output_path("8_budget.png"), mark=settings.BUDGET_CRORE)


if __name__ == "__main__":
    main()
