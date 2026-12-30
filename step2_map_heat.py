"""
Step 2: where is it hottest, and where does it feel worst?

Makes the heat maps and the list of hotspots.

    python step2_map_heat.py
"""

import numpy as np
import pandas as pd

import settings
from heat import files, heat_stress, hotspots, maps
from heat.grid import make_grid, save_layers
from heat.table import one_day


def heat_on_every_pass(scenes, layers, weather):
    """Surface temperature and "feels like" temperature, one map for each pass."""
    surface, feels = [], []
    for date, scene in scenes.items():
        cells = one_day(scene, layers, weather.loc[date])
        surface.append(scene["surface_temp"])
        feels.append(heat_stress.feels_like(cells))
    return np.array(surface), np.array(feels)


def years_agree(surface, feels, dates, inside):
    """
    Are the same places hot every year? Find hotspots in the first years and in
    the last year separately, and see how much of the first set shows up again.
    """
    last_year = max(date[:4] for date in dates)
    is_last = np.array([date.startswith(last_year) for date in dates])

    def found_in(chosen):
        score = hotspots.heat_stress_score(
            np.nanmean(surface[chosen], axis=0), np.nanmean(feels[chosen], axis=0), inside)
        return score > hotspots.CERTAIN

    early, late = found_in(~is_last), found_in(is_last)
    return (early & late).sum() / early.sum(), last_year


def main():
    city, grid = files.city(), make_grid(files.city())
    layers, scenes = files.load_city_layers(), files.load_scenes()
    weather = files.load_weather()
    when = files.season_note(weather)
    weather = weather.set_index("date")
    places = pd.read_csv(files.data_path("places.csv"))
    inside = hotspots.city_cells(layers)

    every_surface, every_feels = heat_on_every_pass(scenes, layers, weather)
    surface, feels = np.nanmean(every_surface, axis=0), np.nanmean(every_feels, axis=0)
    score = hotspots.heat_stress_score(surface, feels, inside)
    groups = hotspots.number_hotspots(score)
    table = hotspots.describe_hotspots(groups, feels, surface, layers, places, grid)
    table.round(3).to_csv(files.output_path("hotspots.csv"), index=False)
    save_layers(files.output_path("heat_maps.tif"), grid, {
        "surface_temp": surface, "feels_like": feels,
        "hotspot_score": score, "hotspot_number": groups,
    })

    figure, axes = maps.new_map(f"How hot {city['name']} gets", when +
                                " Surface temperature from Landsat 8. Weather from ERA5.", panels=2)
    maps.draw_values(axes[0], grid, surface, maps.HEAT, "Surface temperature (°C)",
                     title="The ground")
    maps.draw_values(axes[1], grid, feels, maps.HEAT, "Feels-like temperature, UTCI (°C)",
                     title="A person standing outside")
    maps.save(figure, files.output_path("1_heat_maps.png"))

    top = table.head(10)
    figure, axes = maps.new_map(f"Heat hotspots in {city['name']}", when +
                                " Hotspot: ground and feels-like temperature both stand out from the"
                                " rest of the city (Gi* above 2.58), at least 25 hectares."
                                " Numbers: the 10 hotspots with the most people.")
    maps.draw_kinds(axes[0], grid, np.where(groups > 0, 2, np.where(inside, 1, 0)),
                    [(1, "City", maps.CITY_GREY), (2, "Hotspot", maps.ORANGE)])
    maps.write_numbers(axes[0], grid, top)
    maps.save(figure, files.output_path("2_hotspots.png"))

    again, last_year = years_agree(every_surface, every_feels, list(scenes), inside)
    files.remember(
        season=files.hot_season(), passes=len(scenes),
        passes_in_test_year=sum(date.startswith(str(settings.TEST_YEAR)) for date in scenes),
        city_surface_c=np.nanmean(surface[inside]), city_feels_like_c=np.nanmean(feels[inside]),
        hotspots=len(table), hotspot_ha=table["area_ha"].sum(), hotspot_people=table["people"].sum(),
        hotspot_surface_c=np.nanmean(surface[groups > 0]), hotspots_hot_again=again,
        biggest_hotspots=list(dict.fromkeys(table["near"]))[:3])

    print(f"\nCity average: the ground is {np.nanmean(surface[inside]):.1f} C and it feels like "
          f"{np.nanmean(feels[inside]):.1f} C "
          f"({heat_stress.class_name(np.nanmean(feels[inside]))} heat stress).")
    print(f"{len(table)} hotspots cover {table['area_ha'].sum():,} hectares, "
          f"home to about {table['people'].sum():,} people.")
    print(f"{again:.0%} of the hotspot area of the earlier years is a hotspot in {last_year} too.\n")
    top.insert(0, "no", range(1, len(top) + 1))
    print(top[["no", "near", "area_ha", "surface_c", "feels_like_c", "people"]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
