"""Where every file lives, and small helpers to load them again."""

import calendar
import glob
import json
import os

import pandas as pd

import settings
from heat.grid import load_layers

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def city():
    return settings.CITIES[settings.CITY]


def data_path(*parts):
    return os.path.join(HERE, "data", settings.CITY, *parts)


def output_path(*parts):
    path = os.path.join(HERE, "outputs", settings.CITY, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def load_city_layers():
    return load_layers(data_path("city_layers.tif"))


def load_weather():
    return pd.read_csv(data_path("weather.csv"))


def load_scenes():
    """All satellite passes as {date: layers}, oldest first."""
    paths = sorted(glob.glob(data_path("scenes", "*.tif")))
    if not paths:
        raise SystemExit("No satellite data found. Run step1_download_data.py first.")
    return {os.path.basename(p)[:-4]: load_layers(p) for p in paths}


def season_note(weather):
    """One sentence for under the maps: which mornings they are an average of."""
    dates = weather["date"]
    india_time = pd.to_datetime(weather["time_utc"]) + pd.Timedelta(hours=5, minutes=30)
    seconds = india_time.dt.hour * 3600 + india_time.dt.minute * 60
    clock = (pd.Timestamp(0) + pd.Timedelta(seconds=seconds.mean())).round("10min")
    return (f"Average of {len(dates)} clear mornings, {hot_season()}, {dates.min()[:4]} to "
            f"{dates.max()[:4]}, about {clock.hour}:{clock.minute:02d} AM.")


def hot_season():
    """The city's hot months in words, such as "April to June"."""
    months = city()["hot_months"]
    return f"{calendar.month_name[months[0]]} to {calendar.month_name[months[-1]]}"


def remember(**numbers):
    """
    Add key numbers to outputs/<city>/summary.json. Step 7 reads them to compare
    the cities, so no number has to be copied by hand.
    """
    path = output_path("summary.json")
    summary = {}
    if os.path.exists(path):
        with open(path) as file:
            summary = json.load(file)
    for name, value in numbers.items():
        summary[name] = value if isinstance(value, (str, dict, list)) else round(float(value), 3)
    with open(path, "w") as file:
        json.dump(summary, file, indent=2)
