"""Where every file lives, and small helpers to load them again."""

import glob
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
