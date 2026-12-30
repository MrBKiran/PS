"""
Step 4: what makes some places hotter than others?

Three simple looks at the same question:

    1. Which land is hot? Just averages of what the satellite measured.
    2. Which information does the model need most? We scramble one kind of
       information at a time and see how much worse the answers get.
    3. What makes a whole DAY hotter? Weather, compared over all passes.

    python step4_find_drivers.py
"""

import joblib
import numpy as np
import pandas as pd

import settings
from heat import files, maps
from heat.model import minus_day_average
from heat.table import DRIVERS, build_table


def heat_by_land(table):
    """Average degrees above or below the city average, for cells of one clear kind."""
    warmer = minus_day_average(table["surface_temp"], table["date"])
    kinds = {
        "Water": table["water"] > 0.9,
        "Trees": table["trees"] > 0.9,
        "Grass and shrubs": table["grass_shrub"] > 0.9,
        "Farmland": table["crops"] > 0.9,
        "Bare ground": table["bare"] > 0.9,
        "Built up, homes and shops": (table["built"] > 0.9) & (table["industrial"] < 0.1),
        "Built up, factories": (table["built"] > 0.9) & (table["industrial"] > 0.9),
    }
    return pd.DataFrame([
        {"land": name, "degrees": warmer[chosen].mean(),
         "cells": len(table.loc[chosen, ["row", "col"]].drop_duplicates())}
        for name, chosen in kinds.items()]).sort_values("degrees")


def importance(model, table, repeats=3):
    """
    Scramble one group of columns among the cells of the same day. The columns
    still hold realistic numbers, but in the wrong places, so the model is
    misled. The more its misses grow, the more it was relying on that group.
    """
    truth = minus_day_average(table["surface_temp"], table["date"])

    def typical_miss(data):
        return np.sqrt(((model.where(data) - truth)**2).mean())

    normal = typical_miss(table)
    rows = []
    for driver, columns in DRIVERS.items():
        misses = []
        for seed in range(repeats):
            order = (table.assign(place=np.arange(len(table))).groupby("date")["place"]
                     .transform(lambda p: np.random.default_rng(seed).permutation(p)))
            scrambled = table.copy()
            scrambled[columns] = table[columns].to_numpy()[order]
            misses.append(typical_miss(scrambled))
        rows.append({"driver": driver, "extra_miss_c": np.mean(misses) - normal})
    return pd.DataFrame(rows).sort_values("extra_miss_c", ascending=False), normal


def days_against_places(table):
    """Of all the ups and downs in the data, how much is the day and how much the place?"""
    day_average = table.groupby("date")["surface_temp"].transform("mean")
    between_days = day_average.var()
    within_days = (table["surface_temp"] - day_average).var()
    return between_days / (between_days + within_days)


def weather_links(table, weather):
    """How closely does each weather number follow the city's temperature, day by day?"""
    days = weather.set_index("date").join(
        table.groupby("date")["surface_temp"].mean().rename("city_surface_temp"))
    names = {"air_temp": "Air temperature", "sky_heat": "Warmth from the sky",
             "vapour": "Moisture in the air", "wind": "Wind", "solar": "Sunshine",
             "soil_moisture": "Soil moisture"}
    return pd.DataFrame([
        {"weather": label, "correlation": days[name].corr(days["city_surface_temp"])}
        for name, label in names.items()]), len(days)


def main():
    weather = files.load_weather()
    table = build_table(files.load_scenes(), files.load_city_layers(), weather)
    model = joblib.load(files.output_path("model.joblib"))
    name = files.city()["name"]

    land = heat_by_land(table)
    land.round(2).to_csv(files.output_path("heat_by_land.csv"), index=False)
    print("1. Degrees above or below the city average (measured by the satellite):")
    print(land.round(1).to_string(index=False))
    maps.bar_chart(
        land["land"], land["degrees"], f"Which land in {name} is hot?",
        "Degrees above or below the average of the whole square (°C)",
        files.season_note(weather) + " Only cells that are more than 90 % one kind of land.",
        files.output_path("4_heat_by_land.png"),
        colour=[maps.ORANGE if d > 0 else maps.BLUE for d in land["degrees"]])

    unseen = table[table["date"].str.startswith(str(settings.TEST_YEAR))]
    city_only = unseen[unseen["built"] >= 0.5]
    everywhere, miss_all = importance(model, unseen.sample(60_000, random_state=0))
    in_city, miss_city = importance(model, city_only.sample(60_000, random_state=0))
    drivers = in_city.rename(columns={"extra_miss_c": "in_the_city"}).merge(
        everywhere.rename(columns={"extra_miss_c": "city_and_countryside"}), on="driver")
    drivers.round(3).to_csv(files.output_path("drivers.csv"), index=False)
    print(f"\n2. How many degrees worse the model gets without each kind of information "
          f"(normal miss: {miss_city:.2f} C in the city, {miss_all:.2f} C everywhere):")
    print(drivers.round(2).to_string(index=False))
    maps.bar_pairs(
        drivers["driver"], drivers["in_the_city"], drivers["city_and_countryside"],
        ["City cells only", "City and countryside"],
        "What the model relies on to find hot places",
        "Extra error when this information is scrambled (°C)",
        f"Tested on {settings.TEST_YEAR}, which the model never saw. Drivers overlap: damp places are "
        "often green, so they share the credit.",
        files.output_path("5_drivers.png"), number="{:.2f}")

    links, days = weather_links(table, weather)
    links.round(3).to_csv(files.output_path("weather_links.csv"), index=False)
    print(f"\n3. {days_against_places(table):.0%} of the ups and downs come from the day, "
          "the rest from the place.")
    degrees = land.set_index("land")["degrees"]
    files.remember(
        share_from_the_day=days_against_places(table),
        factories_hotter_than_homes_c=degrees["Built up, factories"] - degrees["Built up, homes and shops"],
        trees_cooler_than_homes_c=degrees["Built up, homes and shops"] - degrees["Trees"],
        drivers={row.driver: round(row.in_the_city, 2) for row in drivers.itertuples()})
    print(f"   Link between the weather and the city's temperature over {days} days "
          f"(closer to 1 or -1 is stronger, below {1.96 / np.sqrt(days):.2f} can be luck):")
    print(links.sort_values("correlation").round(2).to_string(index=False))


if __name__ == "__main__":
    main()
