"""
Land surface temperature (LST) from the Landsat 8 satellite.

Landsat passes over a city about every 16 days, at roughly 11 in the morning in
India. Besides normal colours it has a heat camera (band 10) that measures the
infrared glow of the ground. Hot ground glows more. Here we turn that glow
into degrees Celsius, one step at a time.

The files come from Google's open Landsat bucket, so no account is needed.
That bucket stops in 2021, which is why settings.py only goes up to that year.
"""

import re

import numpy as np
import requests
from rasterio.enums import Resampling
from scipy.ndimage import binary_dilation

import settings
from heat.grid import read_on_grid

BUCKET = "https://storage.googleapis.com/gcp-public-data-landsat"
LISTING = "https://storage.googleapis.com/storage/v1/b/gcp-public-data-landsat/o"
MOSTLY_CLOUD = 60   # percent of the whole 185 km wide picture


# ------------------------------------------------------- finding the pictures

def list_scenes(path_row, months):
    """Names of all the best quality ("T1") pictures of one path/row in the hot months."""
    names, page = [], None
    while True:
        answer = requests.get(LISTING, timeout=60, params={
            "prefix": f"LC08/01/{path_row}/", "delimiter": "/", "pageToken": page,
        }).json()
        for folder in answer.get("prefixes", []):
            names.append(folder.rstrip("/").split("/")[-1])
        page = answer.get("nextPageToken")
        if page is None:
            break
    return [name for name in names if is_wanted(name, months)]


def is_wanted(name, months):
    # A name looks like LC08_L1TP_148044_20190512_20190521_01_T1
    parts = name.split("_")
    if len(parts) != 7 or parts[6] != "T1":
        return False
    year, month = int(parts[3][:4]), int(parts[3][4:6])
    return year in settings.YEARS and month in months


def file_url(name, ending):
    path_row = f"{name[10:13]}/{name[13:16]}"
    return f"{BUCKET}/LC08/01/{path_row}/{name}/{name}_{ending}"


def read_details(name):
    """Each picture has a small text file with the time, cloud cover and scaling numbers."""
    text = requests.get(file_url(name, "MTL.txt"), timeout=60).text
    return dict(re.findall(r'(\w+) = "?([^"\n]+)"?', text))


def find_scenes(city):
    """
    {date: (name, details)} of every picture that is not mostly cloud, oldest first.
    Clouds over the city itself are checked later, when we have the picture.
    """
    names = list_scenes(city["landsat_path_row"], city["hot_months"])
    found = {}
    for name in sorted(names):   # a few pictures exist twice; the newer version wins
        details = read_details(name)
        if 0 <= float(details["CLOUD_COVER_LAND"]) <= MOSTLY_CLOUD:
            found[details["DATE_ACQUIRED"]] = (name, details)
    return dict(sorted(found.items()))


# ------------------------------------------------------ sunlight bands (2 to 7)

def reflectance(name, details, band, grid):
    """
    Share of sunlight that the ground reflects in one colour band (0 to 1).

    The air adds a little haze that we leave in. We tried the usual trick of
    subtracting the darkest spot in the picture, but a dry city has no truly
    dark spots, and it made the results worse when we compared them with
    Sentinel-2 (see "How good is each ingredient?" in the README).
    """
    raw = read_on_grid(file_url(name, f"B{band}.TIF"), grid, nodata=0)
    scale = float(details[f"REFLECTANCE_MULT_BAND_{band}"])
    offset = float(details[f"REFLECTANCE_ADD_BAND_{band}"])
    sun_height = np.sin(np.radians(float(details["SUN_ELEVATION"])))
    return np.clip((raw * scale + offset) / sun_height, 0, 1)


def vegetation_index(red, near_infrared):
    """NDVI: near 0 for bare ground and roofs, 0.6 or more for thick green plants."""
    return (near_infrared - red) / (near_infrared + red + 1e-6)


def wetness_index(near_infrared, shortwave_infrared):
    """
    NDMI: how much water is in the leaves and the soil. Water soaks up short-wave
    infrared light, so damp ground looks dark there. Dry dusty ground is below 0.
    """
    return ((near_infrared - shortwave_infrared)
            / (near_infrared + shortwave_infrared + 1e-6))


def total_albedo(bands):
    """
    Albedo: share of ALL sunlight that is reflected. White paint is about 0.8,
    asphalt about 0.1. The weights are from Liang (2001), rescaled by Smith (2010).
    """
    return (0.356 * bands[2] + 0.130 * bands[4] + 0.373 * bands[5]
            + 0.085 * bands[6] + 0.072 * bands[7] - 0.0018) / 1.016


# ----------------------------------------------------------- heat band (10)

def emissivity(ndvi):
    """
    How well a surface glows compared with a perfect glower (1.0).

    Plants glow slightly better than bare soil and concrete, so we mix the two
    values by how green the cell is. The two numbers are for Landsat 8 band 10
    from Yu, Guo and Wu (2014). Water (NDVI below 0) gets 0.991.
    """
    green = np.clip((ndvi - 0.2) / (0.5 - 0.2), 0, 1) ** 2
    mixed = 0.9863 * green + 0.9668 * (1 - green)
    return np.where(ndvi < 0, 0.991, mixed)


def surface_temperature(radiance, k1, k2, emissivity, water_vapour):
    """
    Turn the glow seen from space into ground temperature in Celsius.

    This is the "single channel" method of Jimenez-Munoz et al. (2014).
    Water vapour in the air (in g/cm2) absorbs part of the glow and adds some
    of its own. The three psi numbers undo that.
    """
    w = water_vapour
    psi1 = 0.04019 * w**2 + 0.02916 * w + 1.01523
    psi2 = -0.38333 * w**2 - 1.50294 * w + 0.20324
    psi3 = 0.00918 * w**2 + 1.36072 * w - 0.27514

    # Temperature the satellite would report if there were no air in between.
    seen = k2 / np.log(k1 / radiance + 1)

    gamma = seen**2 / (1324 * radiance)
    delta = seen - seen**2 / 1324
    kelvin = gamma * ((psi1 * radiance + psi2) / emissivity + psi3) + delta
    return kelvin - 273.15


# ------------------------------------------------------------------- clouds

def cloud_mask(name, grid):
    """
    True where a cell is cloudy, in cloud shadow or missing.

    Landsat's quality band packs many yes/no answers into the bits of one
    number. We pick out the three that matter to us.
    """
    quality = read_on_grid(file_url(name, "BQA.TIF"), grid, resampling=Resampling.nearest)
    missing = np.isnan(quality) | (quality <= 1)   # 0 and 1: outside the picture
    bits = np.nan_to_num(quality).astype(int)
    cloud = (bits >> 4) & 1 == 1            # bit 4: cloud
    shadow = (bits >> 7) & 3 == 3           # bits 7-8: sure it is a cloud shadow
    thin_cloud = (bits >> 11) & 3 == 3      # bits 11-12: sure it is thin high cloud
    # Cloud edges are fuzzy, so we also drop two cells around every cloud.
    return binary_dilation(cloud | shadow | thin_cloud, iterations=2) | missing


# -------------------------------------------------------- all steps together

def load_scene(name, details, grid, water_vapour):
    """Return temperature, greenness, wetness and albedo maps for one satellite pass."""
    bands = {b: reflectance(name, details, b, grid) for b in (2, 4, 5, 6, 7)}
    ndvi = vegetation_index(bands[4], bands[5])

    raw_heat = read_on_grid(file_url(name, "B10.TIF"), grid, nodata=0)
    radiance = (raw_heat * float(details["RADIANCE_MULT_BAND_10"])
                + float(details["RADIANCE_ADD_BAND_10"]))
    temperature = surface_temperature(
        radiance,
        k1=float(details["K1_CONSTANT_BAND_10"]),
        k2=float(details["K2_CONSTANT_BAND_10"]),
        emissivity=emissivity(ndvi),
        water_vapour=water_vapour,
    )

    layers = {
        "surface_temp": temperature,
        "ndvi": ndvi,
        "wetness": wetness_index(bands[5], bands[6]),
        "albedo": total_albedo(bands),
    }
    hidden = cloud_mask(name, grid)
    for values in layers.values():
        values[hidden] = np.nan
    return layers
