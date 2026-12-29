"""
All the choices you may want to change live in this one file.

To study another city, change CITY. To add a new one, copy an entry in CITIES
and edit it. You can find a city's Landsat path/row on the USGS website
(search for "Landsat path row converter").
"""

# ---------------------------------------------------------------- the place

CITY = "ahmedabad"

CITIES = {
    "ahmedabad": {
        "name": "Ahmedabad",
        "lat": 23.03,
        "lon": 72.58,
        "epsg": 32643,  # the map projection (UTM zone) that covers this city
        "landsat_path_rows": ["148/044", "149/044"],
        "airport_station": "426470-99999",  # used only to check the weather data
    },
    "delhi": {
        "name": "Delhi",
        "lat": 28.64,
        "lon": 77.20,
        "epsg": 32643,
        "landsat_path_rows": ["146/040", "147/040"],
        "airport_station": "421810-99999",
    },
    "hyderabad": {
        "name": "Hyderabad",
        "lat": 17.42,
        "lon": 78.47,
        "epsg": 32644,
        "landsat_path_rows": ["144/048"],
        "airport_station": "431280-99999",
    },
}

BOX_SIZE_KM = 30    # we study a square this wide, centred on the city
CELL_SIZE_M = 100   # Landsat's heat camera cannot see anything smaller than this

# ----------------------------------------------------------------- the time

YEARS = [2018, 2019, 2020, 2021]
MONTHS = [4, 5, 6]        # April to June, the hot season before the monsoon
MAX_CLOUD_PERCENT = 5     # skip pictures cloudier than this

# The model never sees this year while it learns. We use it only as an exam.
TEST_YEAR = 2021
