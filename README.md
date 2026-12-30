# Where are India's big cities hot, and what would cool them?

This project finds the hottest parts of a city from satellite pictures, works out
what makes them hot, and plans where to paint roofs white or plant trees for a
given amount of money. It covers eight cities: **Ahmedabad, Bengaluru, Chennai, Delhi,
Hyderabad, Kolkata, Mumbai and Pune**. Everything runs on real, free data, and you do
not need any account.

![Heat maps of all eight cities](outputs/all_cities.png)

**[See all the cities side by side](outputs/README.md)**, with their hotspots, causes,
plans and how far each one can be trusted.

It is written for people who are new to this. Each step is one short file that you
can read from top to bottom.

## Run it

You need Python 3.11 or newer. The prepared data for all eight cities is in the repo.

```bash
git clone --depth 1 https://github.com/MrBKiran/PS.git
cd PS
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # Mac or Linux
pip install -r requirements.txt
python run_all.py
```

`--depth 1` skips the old versions, which makes the download smaller. The last line works on
one city, Ahmedabad, and takes a few minutes. For the others:

```bash
python run_all.py delhi           # one city
python run_all.py delhi mumbai    # a few cities
python run_all.py all             # every city and the comparison, 10 to 20 minutes
```

The maps, charts and tables land in `outputs/`, in one folder per city.

## What it found

All numbers are averages of clear mornings, around 10 to 11 AM, in each city's own hot season
from 2016 to 2021.

**Hotspots.** The eight cities have 281 hotspots, home to about 8.3 million people. A hotspot
is a group of city cells that stands out from the rest of the *same* city, on the ground and
in how it feels to a person.

**Dry, hard surfaces drive the heat.** In seven cities, whether the surface is dry or damp
tells the model most. In Mumbai, buildings and roads come first. Factory areas are 1.8 to
3.4 °C hotter than homes in every city.

**White roofs cool the surface most, trees help people in the street.** If each idea were used
in all hotspots, the average over the eight cities would be:

| Idea | Surface cooling | Felt in the street |
|---|---|---|
| White roofs and trees | 2.4 °C | 0.5 °C |
| White roofs | 2.2 °C | none |
| Ponds | 1.1 °C | 0.2 °C |
| Trees | 0.4 °C | 0.5 °C |
| Roof gardens | 0.2 °C | none |
| Light roads | 0.1 °C | a little warmer, from glare |

**The plan for Rs 50 crore per city** is mostly white roofs. Treated places get 1.9 to 4.4 °C
cooler on the surface, except in Delhi, where it is only 1.1 °C. In the street you would hardly
feel it (0.1 °C or less), because roofs are up high. If the street matters more to you, raise
`STREET_COUNTS` in `settings.py` and the plan will plant more trees.

Each city's exact cells are in `outputs/<city>/plan.csv`, with latitude and longitude.

![The plan for Mumbai](outputs/mumbai/7_plan.png)

The cooling figures are estimates from the model. Nobody has measured these plans.

## How it works

| Step | File | In one sentence |
|---|---|---|
| 1 | `step1_download_data.py` | Put satellite, weather, building, road and people data on one grid of 100 m cells. |
| 2 | `step2_map_heat.py` | Map how hot the ground is and how hot it feels, then find the hotspots. |
| 3 | `step3_train_model.py` | Teach the model, and test it on places and a year it never saw. |
| 4 | `step4_find_drivers.py` | Measure what makes some places hotter than others. |
| 5 | `step5_test_cooling.py` | Try each cooling idea on the computer. |
| 6 | `step6_make_plan.py` | Pick the best idea for each cell within the budget. |
| 7 | `step7_compare_cities.py` | Put all the cities on one page. |

The steps use small helper files in `heat/`. If you want to understand the project,
read them in this order:

1. `heat/grid.py`: the 100 m grid that everything sits on.
2. `heat/landsat.py`: from the satellite's heat camera to degrees Celsius.
3. `heat/physics.py`: the heat budget of the ground. This is the heart of it.
4. `heat/model.py`: physics first, machine learning second.
5. `heat/cooling.py`: how we "paint" and "plant" on the computer.
6. `heat/plan.py`: how the budget is spent.

### Why physics and machine learning together?

Physics gives a formula: sunlight comes in, and heat leaves by glowing, by wind, by
evaporation and into the ground. It has seven numbers that we fit to the satellite.
On its own the formula misses by about 1.6 °C. A machine learning model then learns
what the formula still gets wrong.

Learning alone is almost as accurate on the usual test, so why keep the physics? Because
hardly any hectare of these cities is really bright today. A model that only learns from
examples has never seen one, so it cannot say what happens when we paint thousands of
roofs. The formula can. The test with real changes below shows the difference.

## How far can you trust it?

**Test 1: hidden places and a hidden year.** We hid 2 km blocks, and all of 2021, while
the model was learning. Then we asked how much hotter or cooler than average each hidden
city cell was. R² is 1 for a perfect answer and 0 for no skill. Average over the eight cities,
city cells only:

| Model | Typical miss, new places | Typical miss, new places in 2021 |
|---|---|---|
| Same temperature everywhere | 2.27 °C | 2.02 °C |
| Physics only | 1.82 °C | 1.59 °C |
| Straight lines (linear regression) | 1.69 °C | 1.49 °C |
| Learning only | 1.55 °C | 1.42 °C |
| **Physics + learning (ours)** | **1.52 °C** | **1.35 °C** |

In 2021 our miss is between 1.1 °C (Hyderabad) and 1.7 °C (Mumbai). R² is between 0.42
(Bengaluru) and 0.63 (Ahmedabad). Bengaluru, Chennai and Delhi are the weakest, so lean on
them less. 2021 has only 3 to 5 clear mornings per city, so it is a small exam.

**Test 2: how hot is the whole city on a new day?** Here we miss by 1.3 to 3.6 °C, depending on
the city. So trust the map of *where* it is hot more than the exact temperature of one day.

**Test 3: places that really changed.** Some city cells became brighter, darker, greener or
less green between 2016-2017 and 2020-2021. We compared them with the average city cell. All
eight cities together:

| Cells that became | How many | Real change | Our model | Learning only |
|---|---|---|---|---|
| only brighter | 1,170 | -0.31 °C | -0.43 °C | -0.21 °C |
| only darker | 887 | +0.41 °C | +0.33 °C | +0.19 °C |
| greener | 4,607 | -0.43 °C | -0.86 °C | -0.52 °C |
| less green | 5,828 | +0.07 °C | +0.37 °C | +0.21 °C |

This is the best evidence we have for the cooling figures, but it is not proof:

- **Brightness works about as the model says.** Brighter cells got about 70 % of the predicted
  cooling, and darker cells heated up a little more than predicted. Single cities jump around
  a lot: Mumbai and Hyderabad match, Ahmedabad and Chennai cooled much less than predicted,
  and Delhi's brighter cells did not cool.
- **The model is too hopeful about greenery.** Greener cells cooled only half as much as it
  said. So the plans count only half of the cooling from plants and damp ground
  (`GREENERY_COUNTS` in `settings.py`). We chose that half from this same test, so the test
  no longer checks it. Cells that lost greenery hardly warmed at all.
- **The real changes were small.** The plans go far beyond what has been tested, and nothing
  here tests ponds, which Delhi's plan uses a lot.

Try a few roofs and measure them before you spend real money.

### How good is each ingredient?

- **Weather.** ERA5 was 0.8 to 2.4 °C cooler than the airports' thermometers. We did not
  correct for it, so the feels-like temperatures are likely too low.
- **Greenness and albedo.** Checked against Sentinel-2 in Ahmedabad on three dates: albedo
  differs by 0.011 to 0.016 and NDVI by 0.036 to 0.047. Wetness is always 0.07 to 0.08 higher,
  which does not matter because we only compare cells with each other. Run
  `python extras/check_with_sentinel2.py` to see it.
- **Hotspots.** Between 42 % (Bengaluru) and 79 % (Mumbai) of the hotspot area of the earlier
  years is a hotspot in 2021 too.

### What this project does not know

- **Only mornings.** Landsat passes at about 10 to 11 AM. Afternoons are hotter, and warm nights
  matter for health. We see neither.
- **Surface is not air.** "2 °C cooler" is the temperature of roofs and ground seen from
  above. The air and the inside of a house cool down by a different, usually smaller, amount.
- **One air temperature for the whole city.** ERA5 cells are 28 km wide, so the feels-like
  map only shows differences from ground heat, reflected sun and tree shade. Shadows of
  buildings are missing.
- **Hills are ignored.** In Pune and Mumbai, slopes that face the sun are hotter. We tried adding
  height and slope, and it made the answers better by less than 0.1 °C, so we kept it simple.
- **Airports are hotspots too.** Runways are dry and hard. Hardly anybody lives there, so the
  plans mostly skip them.
- **The square is 30 km wide.** Suburbs outside it are missing, above all around Delhi and Mumbai.
- **Wind barely counts.** With one wind value for the whole city per day, the formula cannot
  learn much about wind. In six cities that number ends up at the edge of its allowed range.
- **People means residents.** Workers in the factory belts are not counted there.
- **Choices, not facts.** How many roofs can be painted, how many trees fit and what they
  cost are our assumptions. They are all in `settings.py`, with the sources we found. The
  prices for roof gardens and light roads are especially rough.
- **Links are not always causes.** The model learned from places that differ in many ways at
  once. Test 3 helps with this but does not settle it.

## Try your own ideas

Open `settings.py`. You can change the budget, the prices, how bright the roofs get or
which years to use, and then run `python run_all.py` again.

To add a city, copy one of the entries in `CITIES`, change it, and run it with fresh data:

```bash
python run_all.py yourcity --download
```

This downloads only the parts of the files that cover your city, which takes a few minutes.

To check that nothing broke after a change, run `python -m pytest`.

## Data

| What | Source | Notes |
|---|---|---|
| Surface temperature, greenness, albedo | Landsat 8 (USGS), from Google's open bucket | We compute the temperature ourselves from band 10. This bucket ends in 2021. |
| Land cover | ESA WorldCover 2021 | Made from Sentinel-1 and Sentinel-2, 10 m. CC BY 4.0. |
| Weather | ERA5 (Copernicus / ECMWF), from Google's ARCO-ERA5 | Checked against the airport station in NOAA's ISD archive. |
| Buildings and heights | Google Open Buildings 2.5D Temporal, 2020 | CC BY 4.0. |
| Roads, factory areas, place names | Overture Maps, mostly OpenStreetMap | © OpenStreetMap contributors, ODbL. |
| People | High Resolution Settlement Layer (Meta and CIESIN) | CC BY 4.0. |

Some datasets that are often used for this were left out:

- **ECOSTRESS** needs a NASA login, and we wanted everybody to be able to run this. It would
  be the best thing to add next, because it also sees the city in the afternoon and at night.
- **CPCB** weather readings: we found no open file with them for these dates, so the airport
  station does the checking.
- **GHSL and UT-GLOBUS** describe buildings too. Open Buildings already gives us outlines and
  heights, so we did not need them.
- **SOLWEIG and InVEST** are separate programs. Our feels-like step uses the same idea as
  SOLWEIG (all the heat that reaches a person), but much simplified.

## Words

- **Surface temperature (LST):** how hot the ground or roof itself is, not the air.
- **Albedo:** the share of sunlight a surface reflects. Asphalt 0.1, white paint 0.8.
- **NDVI:** a greenness number from satellite colours. Bare ground 0.1, thick plants 0.6 or more.
- **Wetness (NDMI):** high for damp soil and leaves, low for metal sheets, concrete and dust. With
  the sign flipped it is the "built-up index" NDBI.
- **UTCI:** the "feels like" temperature of a person outside. 38 to 46 °C counts as very strong
  heat stress.
- **Hotspot (Gi\*):** a group of hot cells that is too hot and too large to be chance.
- **Crore, lakh:** 10 million and 100 thousand.

## Where the formulas come from

- Surface temperature: Jiménez-Muñoz et al. (2014), single-channel method for Landsat 8.
- Emissivity: Yu, Guo and Wu (2014). Albedo: Liang (2001), rescaled by Smith (2010).
- Feels-like temperature: Bröde et al. (2012) and Di Napoli et al. (2020), through ECMWF's
  `thermofeel` library.
- Hotspots: Getis and Ord (1992), Ord and Getis (1995).
