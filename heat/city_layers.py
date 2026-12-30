"""
What the city is made of: land cover, buildings, roads and people.

These layers barely change from week to week, so we download them once.

    Land cover   ESA WorldCover 2021, a 10 m map made from Sentinel-1 and Sentinel-2
    Buildings    Google Open Buildings 2.5D, 2020: footprints and heights
    Roads        OpenStreetMap, through the Overture Maps download
    People       Meta / CIESIN High Resolution Settlement Layer
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as dataset
import pyarrow.fs as filesystems
import requests
import shapely
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.warp import transform

from heat.grid import block_mean, read_on_grid

WORLDCOVER = "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
OPEN_BUILDINGS = "https://storage.googleapis.com/open-buildings-temporal-data/v1"
PEOPLE = "/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/hrsl-cogs"
OVERTURE = "overturemaps-us-west-2/release"

BUILDING_YEAR = 2020


# ---------------------------------------------------------------- land cover

LAND_COVER_CODES = {
    "trees": [10],
    "grass_shrub": [20, 30],
    "crops": [40],
    "built": [50],
    "bare": [60],
    "water": [0, 80, 90],   # 0 is the open sea, which WorldCover leaves blank
}


def worldcover_tiles(grid):
    """WorldCover comes in 3 x 3 degree tiles named after their south-west corner."""
    west, south, east, north = grid.lonlat_bounds
    return [f"N{lat:02d}E{lon:03d}"
            for lat in range(int(south // 3) * 3, int(north // 3) * 3 + 1, 3)
            for lon in range(int(west // 3) * 3, int(east // 3) * 3 + 1, 3)]


def land_cover(grid):
    """Share of each cell (0 to 1) covered by trees, crops, water and so on."""
    fine = grid.finer(10)  # 10 m cells, the same as WorldCover
    codes = np.zeros(fine.shape)
    for tile in worldcover_tiles(grid):
        url = f"{WORLDCOVER}/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
        piece = read_on_grid(url, fine, resampling=Resampling.nearest)
        codes = np.where(np.isnan(piece), codes, piece)
    return {name: block_mean(np.isin(codes, wanted).astype(float), 10)
            for name, wanted in LAND_COVER_CODES.items()}


# ----------------------------------------------------------------- buildings

def list_building_files(grid):
    """
    Google lists every Open Buildings file and its corner position in "manifest"
    files, one for each big region. Returns [(url, left, bottom, right, top)].
    """
    listing = requests.get(
        "https://storage.googleapis.com/storage/v1/b/open-buildings-temporal-data/o",
        params={"prefix": "v1/manifests/", "maxResults": 1000}, timeout=60).json()
    ending = f"_EPSG_{grid.epsg}_{BUILDING_YEAR}_06_30.json"

    files = []
    for item in listing["items"]:
        if not item["name"].endswith(ending):
            continue
        region = item["name"].split("/")[-1]
        manifest = requests.get(f"{OPEN_BUILDINGS}/manifests/{region}", timeout=120).json()
        folder = manifest["uriPrefix"].replace("gs://", "/vsicurl/https://storage.googleapis.com/")
        for source in manifest["tilesets"][0]["sources"]:
            corner, size = source["affineTransform"], source["dimensions"]
            left, top = corner["translateX"], corner["translateY"]
            files.append((folder + source["uris"][0], left, top + corner["scaleY"] * size["height"],
                          left + corner["scaleX"] * size["width"], top))
    return only_touching(files, grid)


def only_touching(files, grid):
    left, bottom, right, top = grid.bounds
    return [f for f in files if f[1] < right and f[3] > left and f[2] < top and f[4] > bottom]


def buildings_in_part(part, files):
    """Roof share and average roof height (m) for one small square of the city."""
    fine = part.finer(25)  # 4 m cells, the true detail of this dataset
    presence = np.zeros(fine.shape, dtype="float32")
    height = np.zeros(fine.shape, dtype="float32")
    for url, *_ in only_touching(files, part):
        # The files are drawn at 0.5 m, so shrink=8 gives the 4 m copy.
        for band, target in [(3, presence), (2, height)]:
            piece = read_on_grid(url, fine, band, Resampling.nearest, shrink=8)
            np.copyto(target, piece, where=~np.isnan(piece))

    is_roof = presence > 0.5
    roof_share = block_mean(is_roof.astype(float), 25)
    height_sum = block_mean(np.where(is_roof, height, 0), 25)
    average_height = np.divide(height_sum, roof_share,
                               out=np.zeros_like(roof_share), where=roof_share > 0.01)
    return roof_share, average_height


def buildings(grid):
    """
    Share of each cell under a roof, and the average height of those roofs.

    At 4 m detail a whole city would fill the memory of a small computer, so we
    do it in 36 smaller squares and put the results back together.
    """
    files = list_building_files(grid)
    parts = grid.split(6)
    with ThreadPoolExecutor(6) as pool:  # six downloads at a time
        done = list(pool.map(lambda part: buildings_in_part(part, files), parts))

    def join(which):
        squares = [result[which] for result in done]
        return np.block([squares[row * 6:row * 6 + 6] for row in range(6)])

    return {"roofs": join(0), "building_height": join(1)}


# --------------------------------------------------- roads, factories, places

# Rough paved width in metres for each kind of road.
ROAD_WIDTHS = {
    "motorway": 20, "trunk": 15, "primary": 12, "secondary": 10, "tertiary": 8,
    "residential": 5, "unclassified": 5, "unknown": 5, "living_street": 4, "service": 4,
}


def read_overture(theme, kind, grid, columns):
    """Read the part of one Overture table that falls inside our grid."""
    s3 = filesystems.S3FileSystem(anonymous=True, region="us-west-2")
    releases = s3.get_file_info(filesystems.FileSelector(OVERTURE))
    newest = max(entry.base_name for entry in releases)
    table = dataset.dataset(f"{OVERTURE}/{newest}/theme={theme}/type={kind}/",
                            filesystem=s3, format="parquet")
    west, south, east, north = grid.lonlat_bounds
    inside = ((pc.field("bbox", "xmin") < east) & (pc.field("bbox", "xmax") > west)
              & (pc.field("bbox", "ymin") < north) & (pc.field("bbox", "ymax") > south))
    return table.to_table(columns=columns, filter=inside).to_pandas()


def to_metres(shapes, grid):
    """Move shapes from longitude/latitude to the metres of our grid."""
    def move(points):
        return np.column_stack(transform("EPSG:4326", grid.crs, points[:, 0], points[:, 1]))
    return shapely.transform(shapely.from_wkb(shapes), move)


def share_covered(shapes, grid):
    """Draw shapes on a 4 m grid, then count how much of each 100 m cell they fill."""
    fine = grid.finer(25)
    drawn = rasterize(shapes, out_shape=fine.shape, transform=fine.transform, dtype="uint8")
    return block_mean(drawn.astype("float32"), 25)


def roads(grid):
    lines = read_overture("transportation", "segment", grid, ["subtype", "class", "geometry"])
    lines = lines[(lines["subtype"] == "road") & lines["class"].isin(ROAD_WIDTHS)]
    widths = lines["class"].map(ROAD_WIDTHS).to_numpy()
    strips = shapely.buffer(to_metres(lines["geometry"], grid), widths / 2)
    return share_covered(strips, grid)


def industrial_land(grid):
    areas = read_overture("base", "land_use", grid, ["class", "geometry"])
    areas = areas[areas["class"] == "industrial"]
    if areas.empty:
        return np.zeros(grid.shape)
    return share_covered(to_metres(areas["geometry"], grid), grid)


def place_names(grid):
    """Names of neighbourhoods, so we can say "Vatva" instead of "row 210, column 188"."""
    places = read_overture("divisions", "division", grid, ["subtype", "names", "geometry"])
    points = shapely.from_wkb(places["geometry"])
    names = [english_name(entry) for entry in places["names"]]
    table = pd.DataFrame({"name": names, "lon": shapely.get_x(points), "lat": shapely.get_y(points)})
    return table.dropna().sort_values("name").reset_index(drop=True)


def english_name(entry):
    """Overture may store names in several scripts. Take the English one if there is one."""
    common = dict(entry["common"]) if entry["common"] is not None else {}
    name = common.get("en", entry["primary"])
    return name if name.isascii() else None


# -------------------------------------------------------------------- people

def people(grid):
    """People living in each cell: everyone, plus the two groups heat harms most."""
    layers = {}
    for name, folder in [("people", "hrsl_general"),
                         ("elderly", "hrsl_elderly_60_plus"),
                         ("small_children", "hrsl_children_under_five")]:
        url = f"{PEOPLE}/{folder}/{folder}-latest.vrt"
        counts = read_on_grid(url, grid, resampling=Resampling.sum)
        layers[name] = np.nan_to_num(counts)
    return layers


# ---------------------------------------------------------------- all layers

def load_city_layers(grid):
    layers = land_cover(grid)
    layers.update(buildings(grid))
    layers["roads"] = roads(grid)
    layers["industrial"] = industrial_land(grid)
    layers.update(people(grid))
    return layers
