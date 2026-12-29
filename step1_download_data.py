"""
Step 1: download everything and put it on one grid.

The prepared files for Ahmedabad are already in data/ahmedabad, so you can skip
this step the first time. Run it when you change the city or the years.
Nothing here needs an account or a password.

    python step1_download_data.py
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from heat import city_layers, files, landsat, weather
from heat.grid import make_grid, save_layers


def download_weather(scenes, city):
    """One row of weather for each satellite pass."""
    era5 = weather.open_era5()

    def one_pass(scene):
        name, details = scene
        moment = pd.Timestamp(f"{details['DATE_ACQUIRED']} {details['SCENE_CENTER_TIME'][:8]}")
        row = weather.weather_at(era5, moment, city["lat"], city["lon"])
        return {"date": details["DATE_ACQUIRED"], "time_utc": moment, "scene": name,
                "sun_height": float(details["SUN_ELEVATION"]), **row}  # degrees above horizon

    with ThreadPoolExecutor(6) as pool:  # six downloads at a time
        return pd.DataFrame(pool.map(one_pass, scenes))


def download_scene(scene, grid, table):
    """Save the maps of one satellite pass, unless clouds hide too much of the city."""
    name, details = scene
    date = details["DATE_ACQUIRED"]
    water_vapour = float(table.loc[table["date"] == date, "water_vapour"].iloc[0])
    layers = landsat.load_scene(name, details, grid, water_vapour)

    clear = np.isfinite(layers["surface_temp"]).mean()
    keep = clear > 0.7
    if keep:
        save_layers(files.data_path("scenes", f"{date}.tif"), grid, layers)
    print(f"  {date}: {clear:.0%} of the city is visible{'' if keep else ', skipped'}")
    return date if keep else None


def main():
    city = files.city()
    grid = make_grid(city)

    print(f"Downloading city layers for {city['name']} (a few minutes) ...")
    layers = city_layers.load_city_layers(grid)
    save_layers(files.data_path("city_layers.tif"), grid, layers)
    city_layers.place_names(grid).to_csv(files.data_path("places.csv"), index=False)

    print("Looking for clear satellite passes ...")
    scenes = landsat.find_clear_scenes(city)
    print(f"Found {len(scenes)}. Getting the weather for each one ...")
    table = download_weather(scenes, city)

    print("Working out ground temperature for each pass ...")
    with ThreadPoolExecutor(4) as pool:
        kept = list(pool.map(lambda scene: download_scene(scene, grid, table), scenes))
    table = table[table["date"].isin(kept)]
    table.to_csv(files.data_path("weather.csv"), index=False, float_format="%.3f")

    print("Checking the weather against the airport's own thermometer ...")
    check = weather.compare_with_station(table, city["airport_station"])
    check.round(2).to_csv(files.data_path("weather_check.csv"), index=False)
    print(check.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
