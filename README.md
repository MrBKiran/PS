# Where is the city hot, and what would cool it?

This project finds the hottest parts of a city from satellite pictures, works out
what makes them hot, and plans where to paint roofs white or plant trees for a
given amount of money. The example city is **Ahmedabad**. Everything runs on real,
free data, and you do not need any account.

![Heat maps of Ahmedabad](outputs/ahmedabad/1_heat_maps.png)

It is written for people who are new to this. Each step is one short file that you
can read from top to bottom.

## Run it

You need Python 3.11 or newer. The prepared data for Ahmedabad is already in the repo.

```bash
git clone https://github.com/MrBKiran/PS.git
cd PS
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # Mac or Linux
pip install -r requirements.txt
python run_all.py
```

It takes a minute or two, or longer if the computer is busy with other things. The maps, charts and tables land in `outputs/ahmedabad`.

## What it found in Ahmedabad

All numbers are averages of 28 clear mornings (about 11 AM) between April and June,
2018 to 2021.

**The hotspots are the factory belts.** 22 hotspots cover 1,540 hectares, where
about 431,000 people live. The biggest ones are near Piplaj, Danilimda, Isanpur and
Nava Naroda. The ground there is 51 to 54 °C, against 49 °C for the city as a whole.

![Hotspots](outputs/ahmedabad/2_hotspots.png)

**Dry, hard surfaces drive the heat.** Factory areas are about 3.5 °C hotter than
homes and shops. Groves are 3 °C cooler than average and open water almost 10 °C cooler.
In this season the dry fields around the city are a little hotter than its homes and
shops, so this is not the classic "hot city, cool countryside" picture.

| What the model needs to know | Extra error without it, city cells |
|---|---|
| Is the surface dry or damp? | 0.91 °C |
| Buildings and roads | 0.61 °C |
| How much sunlight it reflects | 0.26 °C |
| Vegetation | 0.11 °C |
| Other land cover | 0.08 °C |

Weather decides about half of the story (46 %): it makes a whole day hot or mild.
The other half is the place.

**White roofs cool the surface most, trees help people in the street.**

![Cooling ideas](outputs/ahmedabad/6_cooling_ideas.png)

**The plan for Rs 50 crore** treats 821 hectares where about 395,000 people live:

| What | Hectares | Surface cooling | Felt in the street |
|---|---|---|---|
| White roofs | 647 | 2.6 °C | none |
| White roofs and trees | 171 | 2.9 °C | 0.5 °C |
| Ponds, or trees alone | 3 | 1.0 °C | 0.2 to 0.5 °C |

The exact cells are in `outputs/ahmedabad/plan.csv`, with latitude and longitude.
Spending the same money on white roofs from the hottest cell downwards would reach
people with 88 % of this cooling. Spending it all on trees would reach 19 %.

![The plan](outputs/ahmedabad/7_plan.png)

The cooling figures are estimates from the model. Nobody has measured this plan.

## How it works

| Step | File | In one sentence |
|---|---|---|
| 1 | `step1_download_data.py` | Put satellite, weather, building, road and people data on one grid of 100 m cells. |
| 2 | `step2_map_heat.py` | Map how hot the ground is and how hot it feels, then find the hotspots. |
| 3 | `step3_train_model.py` | Teach the model, and test it on places and a year it never saw. |
| 4 | `step4_find_drivers.py` | Measure what makes some places hotter than others. |
| 5 | `step5_test_cooling.py` | Try each cooling idea on the computer. |
| 6 | `step6_make_plan.py` | Pick the best idea for each cell within the budget. |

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
On its own the formula misses by about 1.8 °C. A machine learning model then learns
what the formula still gets wrong.

Learning alone is just as accurate on the usual test, so why keep the physics? Because
hardly any hectare of the city is really bright today. A model that only learns from
examples has never seen one, so it cannot say what happens when we paint thousands of
roofs. The formula can. The test with real changes below shows the difference.

## How far can you trust it?

**Test 1: hidden places and a hidden year.** We hid 2 km blocks, and all of 2021, while
the model was learning. Then we asked how much hotter or cooler than average each hidden
cell was. R² is 1 for a perfect answer and 0 for no skill.

| Model | Typical miss, new places | Typical miss, new places in 2021 | R² in 2021 |
|---|---|---|---|
| Same temperature everywhere | 3.22 °C | 3.36 °C | 0.00 |
| Physics only | 1.87 °C | 1.82 °C | 0.71 |
| Straight lines (linear regression) | 1.66 °C | 1.62 °C | 0.77 |
| Learning only | 1.49 °C | 1.50 °C | 0.80 |
| **Physics + learning (ours)** | **1.48 °C** | **1.54 °C** | **0.79** |

**Test 2: how hot is the whole city on a new day?** Here we miss by 2.3 °C. That is only a
little better than always guessing the average day (3.1 °C). So trust the map of *where*
it is hot more than the exact temperature of one day.

**Test 3: places that really changed.** Between 2018 and 2020 some city cells became
brighter or greener. We compared them with the average city cell.

| Cells that | How many | Real change | Our model | Learning only |
|---|---|---|---|---|
| became brighter | 895 | -0.41 °C | -0.46 °C | -0.21 °C |
| became much brighter | 109 | -1.19 °C | -0.88 °C | -0.52 °C |
| became greener | 866 | -0.17 °C | -0.27 °C | -0.24 °C |

This is the best evidence we have for the cooling figures, but it is not proof. Three
things to keep in mind:

- The real changes were much smaller than the ones in the plan, so the plan goes beyond
  what has been tested.
- The model is probably a bit too hopeful about greenery here.
- We ran the same test in two other cities, and it was mixed. In Delhi, greener cells cooled
  as predicted (0.89 against 0.90 °C), but brighter cells hardly cooled. In Hyderabad it was
  the other way round: the brightest cells cooled by more than predicted, and greener cells
  hardly at all. Those cities have fewer clear passes, so this may be noise.

Try a few roofs and measure them before you spend real money.

### How good is each ingredient?

- **Weather.** ERA5 was 1.9 °C cooler than the airport's thermometer on average over our 28
  mornings. We did not correct for it, so the feels-like temperatures are likely too low.
- **Greenness and albedo.** Against Sentinel-2 on three dates, albedo differs by 0.011 to
  0.016 and NDVI by 0.036 to 0.047. Wetness is always 0.07 to 0.08 higher, which does not
  matter because we only compare cells with each other. Run
  `python extras/check_with_sentinel2.py` to see it.
- **Hotspots.** 70 % of the hotspot area found in 2018 to 2020 is a hotspot in 2021 too.

### What this project does not know

- **Only mornings.** Landsat passes at about 11 AM. Afternoons are hotter, and warm nights
  matter for health. We see neither.
- **Surface is not air.** "2.6 °C cooler" is the temperature of roofs and ground seen from
  above. The air and the inside of a house cool down by a different, usually smaller, amount.
- **One air temperature for the whole city.** ERA5 cells are 28 km wide, so the feels-like
  map only shows differences from ground heat, reflected sun and tree shade. Shadows of
  buildings are missing.
- **Wind barely counts.** With one wind value for the whole city per day, the formula cannot
  learn much about wind and pushes that number to the edge of its allowed range.
- **People means residents.** Workers in the factory belts are not counted there.
- **Choices, not facts.** How many roofs can be painted, how many trees fit and what they
  cost are our assumptions. They are all in `settings.py`, with the sources we found. The
  prices for roof gardens and light roads are especially rough.
- **Links are not always causes.** The model learned from places that differ in many ways at
  once. Test 3 helps with this but does not settle it.

## Try your own ideas

Open `settings.py`. You can change the budget, the prices, how bright the roofs get or
which years to use, and then run `python run_all.py` again.

For another city, set `CITY` to `"delhi"` or `"hyderabad"`, or add your own, and run:

```bash
python run_all.py --download
```

This downloads the parts of the files that cover your city, which takes several minutes.
Delhi and Hyderabad have fewer clear passes (17 and 10, against 28), so lean on their
results less, above all on anything about 2021.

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
