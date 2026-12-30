"""
Step 1: download everything and put it on one grid.

The prepared files for eight cities are already in data/, so you can skip this
step the first time. Run it when you add a city or change the years.
Nothing here needs an account or a password.

    python step1_download_data.py
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

import settings
from heat import city_layers, files, landsat, weather
from heat.grid import make_grid, save_layers


def download_weather(scenes, city):
    """One row of weather for each satellite pass."""
    era5 = weather.open_era5()

    def one_pass(date):
        name, details = scenes[date]
        moment = pd.Timestamp(f"{date} {details['SCENE_CENTER_TIME'][:8]}")
        row = weather.weather_at(era5, moment, city["lat"], city["lon"])
        return {"date": date, "time_utc": moment, "scene": name,
                "sun_height": float(details["SUN_ELEVATION"]),   # degrees above the horizon
                **row}

    with ThreadPoolExecutor(6) as pool:  # six downloads at a time
        return pd.DataFrame(pool.map(one_pass, scenes))


def download_scene(date, scene, grid, table):
    """Save the maps of one satellite pass, unless clouds hide too much of the city."""
    name, details = scene
    water_vapour = float(table.loc[table["date"] == date, "water_vapour"].iloc[0])
    layers = landsat.load_scene(name, details, grid, water_vapour)

    visible = np.isfinite(layers["surface_temp"]).mean()
    keep = visible >= settings.CITY_MUST_BE_VISIBLE
    if keep:
        save_layers(files.data_path("scenes", f"{date}.tif"), grid, layers)
    print(f"  {date}: {visible:.0%} of the city is visible{'' if keep else ', skipped'}")
    return date if keep else None


def main():
    city = files.city()
    grid = make_grid(city)

    print(f"Downloading city layers for {city['name']} (a few minutes) ...")
    layers = city_layers.load_city_layers(grid)
    save_layers(files.data_path("city_layers.tif"), grid, layers)
    city_layers.place_names(grid).to_csv(files.data_path("places.csv"), index=False)

    print("Looking for satellite passes ...")
    scenes = landsat.find_scenes(city)
    print(f"Found {len(scenes)}. Getting the weather for each one ...")
    table = download_weather(scenes, city)

    print("Working out ground temperature for each pass ...")
    with ThreadPoolExecutor(4) as pool:
        kept = list(pool.map(lambda date: download_scene(date, scenes[date], grid, table), scenes))
    table = table[table["date"].isin(kept)]
    table.to_csv(files.data_path("weather.csv"), index=False, float_format="%.3f")

    print("Checking the weather against the airport's own thermometer ...")
    check = weather.compare_with_station(table, city["airport_station"])
    check.round(2).to_csv(files.data_path("weather_check.csv"), index=False)
    print(check.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
