"""
The physics part: a heat budget for one patch of ground.

Think of the ground as a bank account, but for energy:

    MONEY IN    sunlight that is not reflected, plus warmth from the sky
    MONEY OUT   1. warmth glowing back to the sky
                2. heat soaked up and stored in concrete, soil or water
                3. heat used to evaporate water (plants "sweat", ponds dry)
                4. heat carried away by the wind

The ground warms up until money in equals money out. If we write that as an
equation and solve it for temperature, we get one short formula:

                              usable * energy
    ground - air  =  ---------------------------------
                      wind_cooling + usable * glow

Some numbers in it are well known and taken from textbooks. Seven are not known for
this city (how much heat roofs store, how well damp ground cools, ...). We find
those seven by fitting the formula to the satellite data, but only inside ranges
that make physical sense.
"""

import numpy as np
from scipy.optimize import least_squares

STEFAN_BOLTZMANN = 5.67e-8   # how strongly warm things glow, W/m2/K4
EMISSIVITY = 0.97            # land glows at about 97 % of the maximum
STORED_BY_GROUND = 0.30      # dry ground soaks up about 30 % of midday energy

# name: (starting guess, lowest allowed, highest allowed)
UNKNOWNS = {
    "stored_by_roofs":     (0.10, 0.00, 0.40),    # extra share stored under full roof cover
    "driest_ground":       (-0.05, -0.20, 0.10),  # wetness index where nothing evaporates
    "used_per_wetness":    (1.00, 0.10, 5.00),    # share evaporated, per unit of wetness
    "used_by_water":       (0.60, 0.20, 0.90),    # share taken up by open water
    "still_air_cooling":   (10.0, 3.00, 40.0),    # W/m2 per degree when there is no wind
    "wind_cooling":        (3.00, 1.00, 8.00),    # extra for each m/s of wind
    "taller_is_rougher":   (0.02, 0.00, 0.10),    # extra wind cooling per metre of height
}


def ground_minus_air(cells, numbers):
    """
    How many degrees warmer the ground is than the air, from the heat budget.

    cells    table (or dictionary) with the inputs for every cell
    numbers  the unknowns above, in the same order
    """
    n = dict(zip(UNKNOWNS, numbers))
    air_kelvin = cells["air_temp"] + 273.15

    # Money in: absorbed sun, plus warmth from the sky, minus what the ground
    # would glow away if it were exactly as warm as the air.
    energy = ((1 - cells["albedo"]) * cells["solar"]
              + EMISSIVITY * (cells["sky_heat"] - STEFAN_BOLTZMANN * air_kelvin**4))

    # Part of that energy is stored or evaporated and never warms the surface.
    stored = STORED_BY_GROUND + n["stored_by_roofs"] * cells["roofs"]
    damp = np.clip(n["used_per_wetness"] * (cells["wetness"] - n["driest_ground"]), 0, 0.9)
    evaporated = damp * (1 - cells["water"]) + n["used_by_water"] * cells["water"]
    usable = (1 - stored) * (1 - evaporated)

    # Wind carries heat away. Tall buildings stir the air a little more.
    stirring = 1 + n["taller_is_rougher"] * cells["building_height"]
    wind = n["still_air_cooling"] + n["wind_cooling"] * cells["wind"] * stirring

    # A warmer surface also glows more. This is the extra glow per degree.
    glow = 4 * EMISSIVITY * STEFAN_BOLTZMANN * air_kelvin**3

    return usable * energy / (wind + usable * glow)


def predict(cells, numbers):
    """Ground temperature in Celsius from physics alone."""
    return cells["air_temp"] + ground_minus_air(cells, numbers)


def fit(cells, measured):
    """
    Find the unknown numbers that match the satellite best.

    soft_l1 tells the solver not to panic about a few odd cells.
    """
    # The solver nudges each number by a hair to see what happens. That only works
    # with double precision; with the maps' single precision it stops far too early.
    cells = cells.drop(columns="date").astype("float64")
    start, low, high = np.array(list(UNKNOWNS.values())).T
    answer = least_squares(
        lambda numbers: predict(cells, numbers) - measured,
        x0=start, bounds=(low, high), x_scale=high - low, loss="soft_l1",
    )
    return answer.x
