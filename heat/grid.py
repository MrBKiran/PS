"""
The grid: a square of 100 m x 100 m cells laid over the city.

Satellites, weather models and OpenStreetMap all store their data in different
shapes and sizes. Before we can compare them, we put every one of them on this
same grid. After that, "row 10, column 20" means the same place in every layer.
"""

import os
from dataclasses import dataclass

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform, transform_bounds

import settings

# These two lines make reading big files over the internet much faster.
# They stop the reader from asking the server for folder listings.
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "4")


@dataclass
class Grid:
    epsg: int       # map projection, measured in metres
    left: float     # x of the left edge, in metres
    top: float      # y of the top edge, in metres
    cell: float     # width of one cell, in metres
    size: int       # number of rows (and columns, since it is a square)

    @property
    def shape(self):
        return (self.size, self.size)

    @property
    def crs(self):
        return f"EPSG:{self.epsg}"

    @property
    def transform(self):
        return from_origin(self.left, self.top, self.cell, self.cell)

    @property
    def bounds(self):
        """left, bottom, right, top in metres."""
        width = self.size * self.cell
        return (self.left, self.top - width, self.left + width, self.top)

    @property
    def lonlat_bounds(self):
        """west, south, east, north in degrees."""
        return transform_bounds(self.crs, "EPSG:4326", *self.bounds)

    def finer(self, times):
        """The same square cut into smaller cells (times=10 gives 10 m cells)."""
        return Grid(self.epsg, self.left, self.top, self.cell / times, self.size * times)

    def split(self, times):
        """Cut the square into times x times smaller squares, row by row."""
        size = self.size // times
        width = size * self.cell
        return [Grid(self.epsg, self.left + col * width, self.top - row * width, self.cell, size)
                for row in range(times) for col in range(times)]

    def cell_lonlat(self, row, col):
        """Longitude and latitude of the middle of a cell."""
        x = self.left + (np.asarray(col) + 0.5) * self.cell
        y = self.top - (np.asarray(row) + 0.5) * self.cell
        lon, lat = transform(self.crs, "EPSG:4326", np.atleast_1d(x), np.atleast_1d(y))
        return np.array(lon), np.array(lat)


def make_grid(city):
    """Build the grid for one entry of settings.CITIES."""
    x, y = transform("EPSG:4326", f"EPSG:{city['epsg']}", [city["lon"]], [city["lat"]])
    cell = settings.CELL_SIZE_M
    half = settings.BOX_SIZE_KM * 1000 / 2
    # Round to whole cells so the numbers stay neat.
    left = round((x[0] - half) / cell) * cell
    top = round((y[0] + half) / cell) * cell
    return Grid(city["epsg"], left, top, cell, int(2 * half / cell))


def read_on_grid(url, grid, band=1, resampling=Resampling.average,
                 shrink=None, nodata=None):
    """
    Read one band of a map file (from disk or the internet) onto our grid.

    Only the part over our city is downloaded, not the whole file.
    Cells without data come back as NaN ("not a number"). Some files use a plain
    number such as 0 for "no data" without saying so; pass it as nodata.

    Very detailed files also hold smaller, ready-made copies of themselves.
    shrink=8 reads the copy that is 8 times coarser, which is far quicker.
    """
    options = {}
    if shrink is not None:
        with rasterio.open(url) as source:
            options["overview_level"] = source.overviews(band).index(shrink)
    with rasterio.open(url, **options) as source:
        with WarpedVRT(
            source,
            src_nodata=source.nodata if nodata is None else nodata,
            crs=grid.crs,
            transform=grid.transform,
            width=grid.size,
            height=grid.size,
            resampling=resampling,
        ) as on_grid:
            values = on_grid.read(band, masked=True)
    return values.astype("float32").filled(np.nan)


def block_mean(fine, times):
    """Average a finer grid down to the main grid, e.g. 10 m cells to 100 m."""
    rows, cols = fine.shape
    blocks = fine.reshape(rows // times, times, cols // times, times)
    return blocks.mean(axis=(1, 3))


# How finely we store each kind of number. Whole numbers take far less space than
# decimals, so 48.3 degrees is stored as 483 with a note saying "times 0.1".
STEPS = {
    "surface_temp": 0.1, "feels_like": 0.01, "hotspot_score": 0.01, "hotspot_number": 1,
    "ndvi": 0.01, "wetness": 0.005, "albedo": 0.005,
    "building_height": 0.1,
    "people": 0.1, "elderly": 0.1, "small_children": 0.1,
}
NO_DATA = -32768


def save_layers(path, grid, layers):
    """Save a dictionary of {name: 2-D array} as one GeoTIFF with named bands."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with rasterio.open(
        path, "w", driver="GTiff", dtype="int16", nodata=NO_DATA,
        width=grid.size, height=grid.size, count=len(layers),
        crs=grid.crs, transform=grid.transform,
        compress="deflate", predictor=2, zlevel=9, interleave="band",
    ) as out:
        steps = [STEPS.get(name, 0.001) for name in layers]
        for number, (name, values) in enumerate(layers.items(), start=1):
            whole = np.round(np.nan_to_num(values) / steps[number - 1])
            out.write(np.where(np.isnan(values), NO_DATA, whole).astype("int16"), number)
            out.set_band_description(number, name)
        out.scales = steps


def load_layers(path):
    """Read a file made by save_layers back into {name: 2-D array}."""
    layers = {}
    with rasterio.open(path) as source:
        for number, name in enumerate(source.descriptions, start=1):
            whole = source.read(number, masked=True).astype("float32")
            layers[name] = (whole * source.scales[number - 1]).astype("float32").filled(np.nan)
    return layers
