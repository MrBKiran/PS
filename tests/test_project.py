"""
Small checks that run in a few seconds:  python -m pytest

They use tiny made-up cities, never real results. Each one tests a promise that
the project makes, such as "the plan never spends more than the budget".
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import settings
from heat import cooling, heat_stress, hotspots, landsat, physics, plan
from heat.model import HeatModel
from heat.table import FEATURES, WEATHER

PHYSICS_START = [start for start, _, _ in physics.UNKNOWNS.values()]


def made_up_cells(count=6000, days=6, seed=0):
    """A made-up city whose temperature follows the heat budget, plus some noise."""
    random = np.random.default_rng(seed)
    table = pd.DataFrame({name: random.uniform(0, 0.3, count) for name in FEATURES})
    table["wetness"] = random.uniform(-0.05, 0.3, count)
    table["albedo"] = random.uniform(0.15, 0.25, count)
    table["building_height"] = random.uniform(0, 20, count)
    day = random.integers(0, days, count)
    table["date"] = [f"2020-04-{d + 1:02d}" for d in day]
    typical = {"air_temp": 34, "vapour": 22, "wind": 2.5, "solar": 890, "direct_solar": 740,
               "sky_heat": 405, "sun_height": 66, "era5_surface_temp": 43}
    for name in WEATHER:
        table[name] = typical[name] * (1 + 0.01 * day)
    table["surface_temp"] = physics.predict(table, PHYSICS_START) + random.normal(0, 0.5, count)
    return table


def one_cell(**changes):
    cell = {"air_temp": 35.0, "vapour": 22.0, "wind": 2.0, "solar": 890.0, "direct_solar": 740.0,
            "sky_heat": 405.0, "sun_height": 66.0, "surface_temp": 50.0, "albedo": 0.2, "trees": 0.0,
            "wetness": 0.0, "water": 0.0, "roofs": 0.4, "building_height": 8.0}
    cell.update(changes)
    return cell


def test_satellite_temperature_is_right_when_there_is_no_air():
    # A perfect glower at 300 K, seen through almost no water vapour.
    k1, k2 = 774.89, 1321.08
    glow = k1 / (np.exp(k2 / 300) - 1)
    celsius = landsat.surface_temperature(glow, k1, k2, emissivity=1.0, water_vapour=0.0)
    assert celsius == pytest.approx(300 - 273.15, abs=1.0)


def test_heat_budget_behaves_like_the_real_world():
    normal = physics.predict(one_cell(), PHYSICS_START)
    assert 40 < normal < 65                                                      # believable
    assert physics.predict(one_cell(albedo=0.5), PHYSICS_START) < normal         # white is cooler
    assert physics.predict(one_cell(wetness=0.3), PHYSICS_START) < normal        # damp is cooler
    assert physics.predict(one_cell(wind=6.0), PHYSICS_START) < normal           # wind cools


def test_shade_and_cool_ground_feel_better():
    normal = heat_stress.feels_like(one_cell())
    assert heat_stress.feels_like(one_cell(trees=0.5)) < normal
    assert heat_stress.feels_like(one_cell(surface_temp=40.0)) < normal
    assert heat_stress.feels_like(one_cell(albedo=0.5)) > normal   # glare from bright ground


def test_model_learns_and_white_surfaces_never_heat_up():
    table = made_up_cells()
    model = HeatModel().fit(table)
    assert (model.predict(table) - table["surface_temp"]).abs().mean() < 1.0
    # 0.45 is far brighter than any cell the model has seen.
    brighter = table.assign(albedo=0.45)
    assert (model.raw(brighter) - model.raw(table)).mean() < -2


def test_a_hot_patch_is_found_and_a_single_hot_cell_is_not():
    values = np.random.default_rng(0).normal(45, 1, (60, 60))
    values[20:30, 20:30] += 4
    values[50, 50] += 4
    everywhere = np.ones((60, 60), dtype=bool)
    groups = hotspots.number_hotspots(hotspots.hotspot_score(values, everywhere))
    assert groups[25, 25] > 0
    assert groups[50, 50] == 0


def test_planting_trees_only_uses_open_ground():
    cells = {name: np.array([[0.2, 0.95]]) for name in ["roofs", "trees"]}
    cells.update(roads=np.array([[0.1, 0.1]]), water=np.zeros((1, 2)),
                 ndvi=np.array([[0.15, 0.4]]), wetness=np.array([[0.0, 0.12]]),
                 albedo=np.array([[0.22, 0.2]]))
    after, share = cooling.plant_trees(cells)
    assert share[0, 0] > 0 and share[0, 1] == 0          # the second cell is already full
    assert (after["trees"] + after["roofs"] + after["roads"])[0, 0] <= 1


def test_only_part_of_the_greenery_effect_is_counted(monkeypatch):
    # A made-up model: 1 degree cooler per 0.1 NDVI and 1 degree cooler per 0.1 albedo.
    def model(table):
        return 50 - 10 * table["ndvi"] - 10 * table["albedo"]
    columns = {**one_cell(), **{name: 0.1 for name in FEATURES}, "era5_surface_temp": 43.0}
    before = {name: np.full((2, 2), value) for name, value in columns.items()}
    greener = dict(before, ndvi=before["ndvi"] + 0.1)
    brighter = dict(before, albedo=before["albedo"] + 0.1)
    monkeypatch.setattr("settings.GREENERY_COUNTS", 0.5)
    assert cooling.cooler_by(model, before, greener) == pytest.approx(-0.5)
    assert cooling.cooler_by(model, before, brighter) == pytest.approx(-1.0)


def test_every_city_has_all_its_settings():
    needed = {"name", "lat", "lon", "epsg", "landsat_path_row", "hot_months", "airport_station"}
    for city in settings.CITIES.values():
        assert set(city) == needed
        assert city["epsg"] == 32601 + int((city["lon"] + 180) // 6)   # the right UTM zone


def test_plan_stays_in_budget_and_beats_a_simple_rule():
    random = np.random.default_rng(0)
    benefits, costs = random.uniform(0, 10, (200, 3)), random.uniform(1, 5, (200, 3))
    choice = plan.best_plan(benefits, costs, budget=100)
    assert plan.total(costs, choice) <= 100 * 1.0001
    simple = plan.first_come_plan(benefits, costs, 100, idea=0, order=np.arange(200))
    assert plan.total(benefits, choice) > plan.total(benefits, simple)
