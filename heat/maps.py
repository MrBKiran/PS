"""Drawing maps and charts. Every picture in outputs/ is made with these helpers."""

import matplotlib

matplotlib.use("Agg")  # draw straight to files, no window needed

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Patch
from matplotlib.patheffects import withStroke
from rasterio.warp import transform

INK = "#191919"
SOFT_INK = "#666666"
LINE = "#e7e7e7"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
EMPTY = "#efefef"   # clouds, or land outside the city
CITY_GREY = "#cfcfcf"

# One colour from light to dark, so darker always means more.
HEAT = LinearSegmentedColormap.from_list("heat", ["#fff1e8", "#f9b08a", "#f47230", "#b8430f", "#5e1d02"])
COOL = LinearSegmentedColormap.from_list("cool", ["#e9f3fe", "#9dc8f7", "#338ced", "#1757ac", "#0a2c5e"])

plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.labelcolor": SOFT_INK,
    "xtick.color": SOFT_INK, "ytick.color": SOFT_INK, "axes.edgecolor": "#c2c2c2",
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": "white", "savefig.dpi": 150, "savefig.bbox": "tight",
})


def new_map(title, note, panels=1):
    """An empty figure with one or more square map panels."""
    figure, axes = plt.subplots(1, panels, figsize=(7.2 * panels, 7.6), squeeze=False)
    figure.suptitle(title, x=0.02, ha="left", fontsize=14, fontweight="bold")
    figure.text(0.02, 0.01, note, ha="left", va="bottom", fontsize=8.5, color=SOFT_INK, wrap=True)
    figure.subplots_adjust(top=0.90, bottom=0.13, left=0.02, right=0.98, wspace=0.06)
    return figure, axes[0]


def draw_values(axis, grid, values, colours, label, low=None, high=None, title=None, behind=None):
    """
    Colour every cell by its value and add a colour bar and a scale bar.
    behind is an optional mask to show in grey where there is no value.
    """
    low = np.nanpercentile(values, 2) if low is None else low
    high = np.nanpercentile(values, 98) if high is None else high
    axis.set_facecolor(EMPTY)
    if behind is not None:
        axis.imshow(np.where(behind, 1, np.nan), cmap=ListedColormap([CITY_GREY]), interpolation="nearest")
    picture = axis.imshow(values, cmap=colours, vmin=low, vmax=high, interpolation="nearest")
    bar = axis.figure.colorbar(picture, ax=axis, orientation="horizontal",
                               fraction=0.035, pad=0.02, extend="both")
    bar.set_label(label)
    bar.outline.set_visible(False)
    tidy(axis, grid, title)


def draw_kinds(axis, grid, codes, kinds, title=None, window=None):
    """
    Colour cells by category. kinds is a list of (code, name, colour).
    Cells whose code is not in the list stay light grey.
    window = (top row, left column, size) zooms in on one square.
    """
    picture = np.zeros(codes.shape)
    for position, (code, _, _) in enumerate(kinds, start=1):
        picture[codes == code] = position
    colours = ListedColormap([EMPTY] + [colour for _, _, colour in kinds])
    axis.imshow(picture, cmap=colours, vmin=-0.5, vmax=len(kinds) + 0.5, interpolation="nearest")
    axis.legend(handles=[Patch(color=colour, label=name) for _, name, colour in kinds],
                loc="upper left", bbox_to_anchor=(0, -0.01), ncols=3, frameon=False, fontsize=9)
    tidy(axis, grid, title, window)


def outline(axis, mask, colour=INK, width=0.8):
    """Draw a thin line around the True cells of a mask."""
    axis.contour(mask.astype(float), levels=[0.5], colors=colour, linewidths=width)


def tidy(axis, grid, title, window=None):
    """Remove the axis numbers, zoom if asked, and draw a scale bar in the lower left corner."""
    axis.set_xticks([])
    axis.set_yticks([])
    for side in axis.spines.values():
        side.set_visible(False)
    if title:
        axis.set_title(title)
    top, left, size = window or (0, 0, grid.size)
    axis.set_xlim(left - 0.5, left + size - 0.5)
    axis.set_ylim(top + size - 0.5, top - 0.5)
    km = 5 if size * grid.cell > 15_000 else 1
    start, y = left + 0.03 * size, top + 0.96 * size
    axis.plot([start, start + km * 1000 / grid.cell], [y, y], color=INK, linewidth=2)
    axis.text(start + km * 500 / grid.cell, y - 0.012 * size, f"{km} km",
              ha="center", va="bottom", fontsize=8.5)


def write_numbers(axis, grid, table):
    """Write 1, 2, 3 ... on the map and list the names that go with them on the side."""
    x, y = transform("EPSG:4326", grid.crs, list(table["lon"]), list(table["lat"]))
    glow = [withStroke(linewidth=3, foreground="white")]
    for number, (x_metres, y_metres) in enumerate(zip(x, y), start=1):
        axis.text((x_metres - grid.left) / grid.cell, (grid.top - y_metres) / grid.cell,
                  number, fontsize=11, fontweight="bold", ha="center", va="center",
                  path_effects=glow)
    names = "\n".join(f"{number}  {name}" for number, name in enumerate(table["near"], start=1))
    axis.text(1.02, 1, "Close to\n" + names, transform=axis.transAxes, ha="left", va="top",
              fontsize=9.5, linespacing=1.5)


def bar_chart(names, values, title, label, note, path, colour=BLUE, number="{:.1f}"):
    """Horizontal bars, biggest value on top, with the number at the end of each."""
    order = np.argsort(np.asarray(values))
    names, values = np.array(names)[order], np.array(values)[order]
    if not isinstance(colour, str):
        colour = np.array(colour)[order]
    figure, axis = plt.subplots(figsize=(8, 1.4 + 0.42 * len(names)))
    axis.barh(names, values, color=colour, height=0.55)
    room = max(np.abs(values).max() * 0.02, 1e-9)
    for y, value in enumerate(values):
        axis.text(value + (room if value >= 0 else -room), y, number.format(value),
                  va="center", ha="left" if value >= 0 else "right", fontsize=9)
    axis.axvline(0, color="#c2c2c2", linewidth=1)
    axis.margins(x=0.12)
    axis.tick_params(axis="y", length=0, labelcolor=INK)
    axis.spines["left"].set_visible(False)
    axis.set_title(title, pad=12)
    axis.set_xlabel(label)
    finish(figure, note, path)


def bar_pairs(names, first, second, labels, title, axis_label, note, path, number="{:.1f}"):
    """Two bars per name, to compare two measurements that share one unit."""
    names, first, second = list(names)[::-1], list(first)[::-1], list(second)[::-1]
    y, room = np.arange(len(names)), 0.01 * max(first + second)
    figure, axis = plt.subplots(figsize=(8, 1.6 + 0.62 * len(names)))
    for shift, values, colour, label in [(0.19, first, BLUE, labels[0]),
                                         (-0.19, second, ORANGE, labels[1])]:
        axis.barh(y + shift, values, height=0.34, color=colour, label=label)
        for position, value in zip(y + shift, values):
            text = number.format(value)
            text = text.lstrip("-") if float(text) == 0 else text   # no "-0.0"
            axis.text(max(value, 0) + room, position, text, va="center", fontsize=9)
    axis.set_yticks(y, names)
    axis.tick_params(axis="y", length=0, labelcolor=INK)
    axis.spines["left"].set_visible(False)
    axis.axvline(0, color="#c2c2c2", linewidth=1)
    axis.margins(x=0.08)
    axis.set_xlabel(axis_label)
    axis.set_title(title, pad=30)
    axis.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=2, frameon=False)
    finish(figure, note, path)


def line_chart(x, y, title, x_label, y_label, note, path, mark=None):
    """One line, with a dot and its value at the point we want people to notice."""
    figure, axis = plt.subplots(figsize=(7, 4.2))
    axis.plot([0, *x], [0, *y], color=BLUE, linewidth=2)
    axis.grid(axis="y", color=LINE, linewidth=0.8)
    axis.set_axisbelow(True)
    if mark in x:
        value = y[list(x).index(mark)]
        axis.plot(mark, value, "o", color=BLUE, markersize=8, markeredgecolor="white")
        axis.annotate(f"{mark}: {value:.0f} %", (mark, value), xytext=(10, -14),
                      textcoords="offset points", fontweight="bold")
    axis.set_xlim(0)
    axis.set_ylim(0, 105)
    axis.set_title(title, pad=12)
    axis.set_xlabel(x_label)
    axis.set_ylabel(y_label)
    finish(figure, note, path)


def finish(figure, note, path):
    """Add the small print under a chart, save it and close it."""
    if note:
        figure.text(0.01, -0.02, note, ha="left", va="top", fontsize=8.5, color=SOFT_INK, wrap=True)
    save(figure, path)


def save(figure, path):
    figure.savefig(path)
    plt.close(figure)
    print(f"  saved {path.split('outputs/')[-1]}")
