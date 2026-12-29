"""
How hot it FEELS to a person standing outside.

Ground temperature alone does not tell us that. A person is also heated by the
sun, by warm air and by damp air, and cooled by wind. The index that puts all of
this into one "feels like" temperature is the UTCI (Universal Thermal Climate
Index). Weather services use it for heat warnings.

The formulas come from thermofeel, a small library by the European weather
centre (ECMWF). Our job is to feed it the right numbers for every cell.
"""

import numpy as np
import thermofeel

from heat.physics import EMISSIVITY, STEFAN_BOLTZMANN

# Official UTCI heat classes: (from this many degrees C, name)
CLASSES = [
    (-99, "no heat stress"),
    (26, "moderate"),
    (32, "strong"),
    (38, "very strong"),
    (46, "extreme"),
]

# A leafy tree stops about 80 % of direct sunlight.
SHADE_UNDER_TREES = 0.8


def radiant_temperature(cells):
    """
    "Mean radiant temperature": all the glow and sunlight hitting a person,
    written as one temperature. This is where hot ground makes itself felt.
    """
    # Averaged over the cell, tree shade removes part of the direct sunlight.
    direct = cells["direct_solar"] * (1 - SHADE_UNDER_TREES * cells["trees"])
    scattered = cells["solar"] - cells["direct_solar"]
    sun = direct + scattered

    ground_kelvin = cells["surface_temp"] + 273.15
    ground_glow = (EMISSIVITY * STEFAN_BOLTZMANN * ground_kelvin**4
                   + (1 - EMISSIVITY) * cells["sky_heat"])

    sun_height = np.sin(np.radians(cells["sun_height"]))
    kelvin = thermofeel.calculate_mean_radiant_temperature(
        ssrd=sun,                                   # sunlight coming down
        ssr=sun - cells["albedo"] * sun,            # sunlight kept by the ground
        dsrp=direct / sun_height,                   # strength of the sunbeam itself
        fdir=direct,                                # its share on flat ground
        strd=cells["sky_heat"],                     # glow from the sky
        strr=cells["sky_heat"] - ground_glow,       # sky glow minus ground glow
        cossza=sun_height,                          # how high the sun stands
    )
    return kelvin - 273.15


def feels_like(cells):
    """UTCI in degrees C for every cell."""
    kelvin = thermofeel.calculate_utci(
        t2_k=np.asarray(cells["air_temp"] + 273.15, dtype=float),
        va=np.asarray(np.clip(cells["wind"], 0.5, 17), dtype=float),  # range UTCI allows
        mrt=np.asarray(radiant_temperature(cells) + 273.15, dtype=float),
        ehPa=np.asarray(cells["vapour"], dtype=float),
    )
    return kelvin - 273.15


def class_name(utci):
    """The official name for one UTCI value."""
    return [name for start, name in CLASSES if utci >= start][-1]
