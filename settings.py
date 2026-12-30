"""
All the choices you may want to change live in this one file.

To add a city, copy an entry in CITIES and edit it. You can find a city's Landsat
path/row on the USGS website (search for "Landsat path row converter").
"""

# ---------------------------------------------------------------- the place

CITY = "ahmedabad"   # the city that the steps work on; run_all.py can do them all

# hot_months: the hottest months before the monsoon arrives, which differ by region.
# airport_station: a real thermometer, used only to check the weather data.
CITIES = {
    "ahmedabad": {
        "name": "Ahmedabad", "lat": 23.03, "lon": 72.58,
        "epsg": 32643,                   # the map projection (UTM zone) for this place
        "landsat_path_row": "149/044",   # the satellite's own street address for it
        "hot_months": [4, 5, 6],
        "airport_station": "426470-99999",
    },
    "bengaluru": {
        "name": "Bengaluru", "lat": 12.97, "lon": 77.59, "epsg": 32643,
        "landsat_path_row": "144/051", "hot_months": [3, 4, 5],
        "airport_station": "433025-99999",
    },
    "chennai": {
        "name": "Chennai", "lat": 13.07, "lon": 80.22, "epsg": 32644,
        "landsat_path_row": "142/051", "hot_months": [3, 4, 5, 6],
        "airport_station": "432790-99999",
    },
    "delhi": {
        "name": "Delhi", "lat": 28.64, "lon": 77.20, "epsg": 32643,
        "landsat_path_row": "146/040", "hot_months": [4, 5, 6],
        "airport_station": "421810-99999",
    },
    "hyderabad": {
        "name": "Hyderabad", "lat": 17.42, "lon": 78.47, "epsg": 32644,
        "landsat_path_row": "144/048", "hot_months": [3, 4, 5],
        "airport_station": "431280-99999",
    },
    "kolkata": {
        "name": "Kolkata", "lat": 22.57, "lon": 88.36, "epsg": 32645,
        "landsat_path_row": "138/044", "hot_months": [3, 4, 5],
        "airport_station": "428090-99999",
    },
    "mumbai": {
        "name": "Mumbai", "lat": 19.09, "lon": 72.92, "epsg": 32643,
        "landsat_path_row": "148/047", "hot_months": [3, 4, 5],
        "airport_station": "430030-99999",
    },
    "pune": {
        "name": "Pune", "lat": 18.53, "lon": 73.86, "epsg": 32643,
        "landsat_path_row": "147/047", "hot_months": [3, 4, 5],
        "airport_station": "430630-99999",
    },
}

BOX_SIZE_KM = 30    # we study a square this wide, centred on the city
CELL_SIZE_M = 100   # Landsat's heat camera cannot see anything smaller than this

# ----------------------------------------------------------------- the time

YEARS = [2016, 2017, 2018, 2019, 2020, 2021]
CITY_MUST_BE_VISIBLE = 0.70   # skip a pass if clouds hide more of the city than this allows

# The model never sees this year while it learns. We use it only as an exam.
TEST_YEAR = 2021

# ------------------------------------------------------------- cooling ideas
#
# How much of each hectare we would treat. These are choices, not measurements.

ROOFS_PAINTED = 0.70          # share of roof area that gets a white coating
WHITE_ROOF_ALBEDO = 0.55      # new coatings reflect 0.75 or more, dusty ones much less
OPEN_GROUND_PLANTED = 0.30    # share of open ground that ends up under tree crowns
ROOFS_PLANTED = 0.25          # share of roof area strong enough for a roof garden
OPEN_GROUND_FLOODED = 0.10    # share of open ground turned into ponds
ROADS_COATED = 0.50           # share of road surface that gets a light coating
LIGHT_ROAD_ALBEDO = 0.30

# In all eight cities together, places that really became greener cooled down about
# half as much as the model said (see outputs/README.md). So we count half of it.
GREENERY_COUNTS = 0.5

# Rough prices in rupees per square metre treated. Please replace them with
# quotes before using the plan for anything real.
COSTS = {
    # Reflective paint is 130 to 170 per m2 (Centre for Science and Environment,
    # "Thermally-Efficient Roofs: The Cool, the Insulated and the Green").
    "paint_roofs": 150,
    # Ahmedabad approved Rs 11.6 crore for 9,000 metro-side trees (DeshGujarat, March
    # 2026), about 12,900 each. We assume a grown crown of 28 m2 (6 m wide).
    "plant_trees": 460,
    # Rs 60 to 80 per square foot in an older estimate by CII-Godrej GBC. We doubled
    # it for price rises since then.
    "plant_roofs": 1500,
    # Sakri lake, Ahmedabad: Rs 17.5 crore for a 78,858 m2 site (DeshGujarat, Nov 2025).
    "dig_ponds": 2200,
    # No good Indian figure found. We assume twice the roof coating, as roads wear faster.
    "coat_roads": 300,
}

BUDGET_CRORE = 50             # money for the plan, in crore rupees (1 crore = 10 million)

# How much a cooler surface (roofs, walls, indoor comfort) counts against a cooler
# street (shade, walking). Equal by default; change it if you disagree.
SURFACE_COUNTS = 0.5
STREET_COUNTS = 0.5
