"""
Trying out cooling ideas on the computer before spending money on the street.

The recipe is always the same:

    1. Take the city as it is on a typical hot morning.
    2. Change the ground the way the idea would (brighter roofs, more trees ...).
    3. Ask the heat model for the temperature before and after.

The change in step 2 uses what the satellite already sees in this very city. For
example, a new patch of trees becomes as green and as damp as the city's own
groves are in the hot season, not as a forest in a textbook.
"""

import numpy as np
import pandas as pd

import settings
from heat import heat_stress, physics
from heat.table import FEATURES, WEATHER, average_nearby, one_day


def typical_day(scenes, layers, weather):
    """The city on an average hot-season morning: the mean of all passes."""
    average = {name: np.nanmean([scene[name] for scene in scenes.values()], axis=0)
               for name in ["surface_temp", "ndvi", "wetness", "albedo"]}
    return one_day(average, layers, weather[WEATHER].mean())


def looks_of(cells, cover):
    """What a cell looks like to the satellite when it is almost all trees (or water)."""
    pure = cells[cover] > 0.9
    return {name: float(np.nanmedian(cells[name][pure])) for name in ["ndvi", "wetness", "albedo"]}


def open_ground(cells):
    """Share of the cell with nothing on it yet: no roof, road, water or tree."""
    return np.clip(1 - cells["roofs"] - cells["roads"] - cells["water"] - cells["trees"], 0, 1)


def mix_in(cells, looks, share):
    """Swap a share of each cell for a surface with other looks."""
    changed = dict(cells)
    for name, value in looks.items():
        changed[name] = cells[name] * (1 - share) + value * share
    return changed


# ---------------------------------------------------------------- the ideas
# Each one returns the changed city and the share of every cell that was treated.

def paint_roofs(cells):
    """
    White, sun-reflecting roofs. We cannot see single roofs in 100 m cells, so we
    take the roof to be as bright today as the cell around it.
    """
    share = settings.ROOFS_PAINTED * cells["roofs"]
    brighter = np.maximum(settings.WHITE_ROOF_ALBEDO, cells["albedo"])
    changed = dict(cells, albedo=cells["albedo"] * (1 - share) + brighter * share)
    return changed, share


def plant_trees(cells):
    share = settings.OPEN_GROUND_PLANTED * open_ground(cells)
    changed = mix_in(cells, looks_of(cells, "trees"), share)
    changed["trees"] = cells["trees"] + share
    return changed, share


def plant_roofs(cells):
    """Roof gardens: green and damp like trees, but no shade on the street."""
    share = settings.ROOFS_PLANTED * cells["roofs"]
    return mix_in(cells, looks_of(cells, "trees"), share), share


def dig_ponds(cells):
    share = settings.OPEN_GROUND_FLOODED * open_ground(cells)
    changed = mix_in(cells, looks_of(cells, "water"), share)
    changed["water"] = cells["water"] + share
    return changed, share


def coat_roads(cells):
    share = settings.ROADS_COATED * cells["roads"]
    brighter = np.maximum(settings.LIGHT_ROAD_ALBEDO, cells["albedo"])
    changed = dict(cells, albedo=cells["albedo"] * (1 - share) + brighter * share)
    return changed, share


IDEAS = {
    "White roofs": [paint_roofs],
    "Trees": [plant_trees],
    "Roof gardens": [plant_roofs],
    "Ponds": [dig_ponds],
    "Light roads": [coat_roads],
    "White roofs and trees": [paint_roofs, plant_trees],
}

# These change the roof, not the street. Someone walking by does not feel them.
UP_ON_THE_ROOF = [paint_roofs, plant_roofs]

# How the satellite recognises plants and damp ground.
GREEN_AND_DAMP = ["ndvi", "wetness", "trees", "green_nearby"]


# ----------------------------------------------------------- before and after

def as_table(cells):
    """Flatten the maps into the table the model expects."""
    names = list(dict.fromkeys(FEATURES + ["water", "building_height", "roofs"] + WEATHER))
    shape = cells["albedo"].shape
    return pd.DataFrame({name: np.broadcast_to(cells[name], shape).ravel() for name in names})


def apply(actions, cells):
    """Carry out one or more actions. Returns the new city and the cost of each cell."""
    changed, cost = cells, 0
    cell_area = settings.CELL_SIZE_M**2
    for action in actions:
        changed, share = action(changed)
        cost = cost + share * cell_area * settings.COSTS[action.__name__]
    # Trees and ponds also cool the cells next to them.
    changed["green_nearby"] = average_nearby(changed["ndvi"])
    changed["water_nearby"] = average_nearby(changed["water"])
    return changed, cost


def cooler_by(predict, before, after):
    """
    Change in degrees C (negative means cooler). predict turns a table into temperatures.

    Our own test shows that the predictions are too hopeful about greenery: places that
    really became greener cooled down only about half as much as predicted. So we work out
    which part of the change comes from greenery and count just a share of that part.
    """
    def difference(changed):
        return (predict(as_table(changed)) - predict(as_table(before))).to_numpy()

    as_dry_as_before = dict(after, **{name: before[name] for name in GREEN_AND_DAMP})
    without_greenery = difference(as_dry_as_before)
    greenery = difference(after) - without_greenery
    change = without_greenery + settings.GREENERY_COUNTS * greenery
    return change.reshape(before["albedo"].shape)


def surface_change(model, before, after):
    """Change in surface temperature according to our model."""
    return cooler_by(model.raw, before, after)


def physics_change(model, before, after):
    """The same question to the physics formula alone, as a second opinion."""
    return cooler_by(lambda cells: physics.predict(cells, model.physics_numbers), before, after)


def street_change(model, before, actions):
    """
    Change in the feels-like temperature of someone standing in the street.
    Only things done at street level count: cooler ground, shade, reflected sun.
    """
    at_street = [action for action in actions if action not in UP_ON_THE_ROOF]
    if not at_street:
        return np.zeros(before["albedo"].shape)
    after, _ = apply(at_street, before)
    after["surface_temp"] = before["surface_temp"] + surface_change(model, before, after)
    return heat_stress.feels_like(after) - heat_stress.feels_like(before)


def try_idea(model, before, actions):
    """Everything we want to know about one idea, as maps."""
    after, cost = apply(actions, before)
    return {
        "surface": surface_change(model, before, after),
        "surface_physics": physics_change(model, before, after),
        "street": street_change(model, before, actions),
        "cost": cost,
    }
