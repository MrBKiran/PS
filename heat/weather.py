"""
Weather at the moment of each satellite pass, from ERA5.

ERA5 is a global weather record made by the European weather centre (ECMWF).
Its cells are about 28 km wide, so the whole city shares one set of numbers.
That means the weather explains why one DAY is hotter than another. It cannot
explain why one STREET is hotter than the next.
"""

import gzip

import numpy as np
import pandas as pd
import requests
import xarray as xr

ERA5 = "gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
STATIONS = "https://noaa-isd-pds.s3.amazonaws.com/data"

# Things measured at an instant.
INSTANT = [
    "2m_temperature", "2m_dewpoint_temperature",
    "10m_u_component_of_wind", "10m_v_component_of_wind",
    "total_column_water_vapour", "volumetric_soil_water_layer_1", "skin_temperature",
]
# Energy added up over the hour before the time label.
SUMMED = [
    "surface_solar_radiation_downwards",
    "total_sky_direct_solar_radiation_at_surface",
    "surface_thermal_radiation_downwards",
]


def vapour_pressure(dewpoint_c):
    """Water vapour in the air, in hPa (Magnus formula)."""
    return 6.112 * np.exp(17.62 * dewpoint_c / (243.12 + dewpoint_c))


def open_era5():
    """Open the online ERA5 archive. Nothing big is downloaded yet."""
    return xr.open_zarr(ERA5, storage_options={"token": "anon"}, chunks=None)


def weather_at(era5, moment, lat, lon):
    """Weather over one point at one moment (moment is in UTC)."""
    moment = pd.Timestamp(moment)
    before, after = moment.floor("h"), moment.floor("h") + pd.Timedelta(hours=1)
    # sel() finds the nearest ERA5 cell, load() downloads just that.
    hours = (era5[INSTANT + SUMMED].sel(time=[before, after])
             .sel(latitude=lat, longitude=lon, method="nearest").load())

    # The pass falls between two hours, so mix them by how close each one is.
    share = (moment - before) / pd.Timedelta(hours=1)
    now = {n: float(hours[n][0]) * (1 - share) + float(hours[n][1]) * share for n in INSTANT}
    # Energy per hour (J/m2) divided by 3600 seconds gives power (W/m2).
    power = {n: float(hours[n][1]) / 3600 for n in SUMMED}

    air_temp = now["2m_temperature"] - 273.15
    vapour = vapour_pressure(now["2m_dewpoint_temperature"] - 273.15)
    return {
        "air_temp": air_temp,                                             # deg C
        "vapour": vapour,                                                 # hPa
        "humidity": 100 * vapour / vapour_pressure(air_temp),             # percent
        "wind": float(np.hypot(now["10m_u_component_of_wind"],
                               now["10m_v_component_of_wind"])),          # m/s
        "solar": power["surface_solar_radiation_downwards"],              # W/m2
        "direct_solar": power["total_sky_direct_solar_radiation_at_surface"],
        "sky_heat": power["surface_thermal_radiation_downwards"],         # W/m2
        "water_vapour": now["total_column_water_vapour"] / 10,            # g/cm2
        "soil_moisture": now["volumetric_soil_water_layer_1"],            # m3 per m3
        "era5_surface_temp": now["skin_temperature"] - 273.15,            # deg C
    }


def station_weather(station, year):
    """
    Real thermometer readings from the city's airport (NOAA's ISD archive).

    We do not feed these to the model. We only use them to check ERA5.
    Each line of the file is one report with numbers at fixed positions.
    """
    file = requests.get(f"{STATIONS}/{year}/{station}-{year}.gz", timeout=120)
    file.raise_for_status()
    rows = []
    for line in gzip.decompress(file.content).decode("latin-1").splitlines():
        air, dew, wind = int(line[87:92]), int(line[93:98]), int(line[65:69])
        if air == 9999:  # 9999 is their code for "missing"
            continue
        rows.append({
            "time": pd.to_datetime(line[15:27], format="%Y%m%d%H%M"),
            "air_temp": air / 10,
            "vapour": vapour_pressure(dew / 10) if dew != 9999 else np.nan,
            "wind": wind / 10 if wind != 9999 else np.nan,
        })
    return pd.DataFrame(rows).set_index("time").sort_index()


def compare_with_station(weather, station):
    """
    Put ERA5 next to the airport reading closest in time (within 45 minutes).
    Returns a table with the average difference for each quantity.
    """
    years = pd.to_datetime(weather["time_utc"]).dt.year.unique()
    readings = pd.concat([station_weather(station, year) for year in years])
    readings = readings[~readings.index.duplicated()]
    nearest = readings.reindex(pd.to_datetime(weather["time_utc"]), method="nearest",
                               tolerance=pd.Timedelta(minutes=45))
    rows = []
    for name in ["air_temp", "vapour", "wind"]:
        gap = weather[name].to_numpy() - nearest[name].to_numpy()
        gap = gap[~np.isnan(gap)]
        rows.append({
            "quantity": name,
            "passes_compared": len(gap),
            "era5_minus_airport": gap.mean(),
            "typical_gap": np.abs(gap).mean(),
        })
    return pd.DataFrame(rows)
