# 8 cities side by side

This page is written by `step7_compare_cities.py`. Click a city to open its maps and tables.

![Heat maps of all cities](all_cities.png)

## Where is it hot?

Surface temperature on clear mornings, 2016 to 2021. Every city is
measured in its own hot season, and hotspots stand out from the rest of the **same** city. So this
table does not say which city is the hottest in India.

| City | Season | Whole city | Inside hotspots | Hotspots | People living there | Most people near |
|---|---|---|---|---|---|---|
| [Ahmedabad](ahmedabad) | April to June | 47.5 °C | 50.6 °C | 24 on 1,848 ha | 522,000 | Thakkarabapa Nagar, DaniLimda, Shastri Nagar |
| [Bengaluru](bengaluru) | March to May | 37.9 °C | 39.7 °C | 45 on 3,576 ha | 1,125,000 | Srigandhanagar, Kodigehalli, Chikka Banavara |
| [Chennai](chennai) | March to June | 42.5 °C | 44.6 °C | 34 on 2,119 ha | 327,000 | Pallavaram, Sri Nagar, Mannurpet |
| [Delhi](delhi) | April to June | 45.0 °C | 47.0 °C | 52 on 7,683 ha | 1,988,000 | Uttam Nagar, Nangloi Extn, Libaspur |
| [Hyderabad](hyderabad) | March to May | 42.3 °C | 44.4 °C | 38 on 5,371 ha | 727,000 | Jahangirabad, Nagarjuna Hills, Ward 13 Hayath Nagar |
| [Kolkata](kolkata) | March to May | 40.1 °C | 42.9 °C | 15 on 5,572 ha | 1,680,000 | Chandni Chowk East, Howrah Maidan, BNR South Colony |
| [Mumbai](mumbai) | March to May | 43.7 °C | 47.6 °C | 34 on 4,021 ha | 1,724,000 | Jarimari, Ganesh Nagar, Adarsh Nagar |
| [Pune](pune) | March to May | 44.3 °C | 47.4 °C | 39 on 2,641 ha | 252,000 | Mahesh Society, Yewalewadi, Wagholi |

## What drives the heat?

The three kinds of information that the model misses most when we scramble them, for city cells.
The last two columns are plain satellite averages.

| City | Strongest driver | Second | Third | Factories against homes | Trees against homes |
|---|---|---|---|---|---|
| [Ahmedabad](ahmedabad) | Dry or damp surface | Buildings and roads | Reflectivity | +3.4 °C | -1.8 °C |
| [Bengaluru](bengaluru) | Dry or damp surface | Buildings and roads | Vegetation | +1.8 °C | -3.5 °C |
| [Chennai](chennai) | Dry or damp surface | Buildings and roads | Vegetation | +1.9 °C | -2.9 °C |
| [Delhi](delhi) | Dry or damp surface | Buildings and roads | Vegetation | +1.8 °C | -3.2 °C |
| [Hyderabad](hyderabad) | Dry or damp surface | Buildings and roads | Vegetation | +2.3 °C | -1.8 °C |
| [Kolkata](kolkata) | Dry or damp surface | Buildings and roads | Reflectivity | +3.1 °C | -5.5 °C |
| [Mumbai](mumbai) | Buildings and roads | Dry or damp surface | Other land cover | +2.0 °C | -3.6 °C |
| [Pune](pune) | Dry or damp surface | Buildings and roads | Vegetation | +2.4 °C | -3.9 °C |

## What would Rs 50 crore do?

The same budget and the same prices everywhere. The cooling figures are estimates from the model,
not measurements.

| City | Treated | People living there | What to do | Surface cooling | Felt in the street |
|---|---|---|---|---|---|
| [Ahmedabad](ahmedabad) | 990 ha | 479,000 | white roofs 947 ha, white roofs and trees 39 ha, ponds 4 ha | 3.0 °C | 0.0 °C |
| [Bengaluru](bengaluru) | 1,528 ha | 727,000 | white roofs 1527 ha, ponds 1 ha | 1.9 °C | 0.0 °C |
| [Chennai](chennai) | 1,128 ha | 269,000 | white roofs 1126 ha, white roofs and trees 2 ha | 3.9 °C | 0.0 °C |
| [Delhi](delhi) | 1,067 ha | 637,000 | white roofs 579 ha, ponds 339 ha, white roofs and trees 81 ha, trees 63 ha, light roads 5 ha | 1.1 °C | 0.1 °C |
| [Hyderabad](hyderabad) | 1,329 ha | 299,000 | white roofs 1325 ha, white roofs and trees 3 ha, ponds 1 ha | 2.8 °C | 0.0 °C |
| [Kolkata](kolkata) | 1,181 ha | 634,000 | white roofs 1174 ha, white roofs and trees 4 ha, ponds 2 ha, light roads 1 ha | 4.4 °C | 0.0 °C |
| [Mumbai](mumbai) | 899 ha | 893,000 | white roofs 874 ha, white roofs and trees 22 ha, ponds 3 ha | 3.6 °C | 0.0 °C |
| [Pune](pune) | 1,306 ha | 191,000 | white roofs 1170 ha, white roofs and trees 98 ha, ponds 31 ha, trees 7 ha | 2.1 °C | 0.1 °C |

## How far can you trust each city?

Miss and R² are for city cells in 2021, in places and a year that the model never
saw. R² is 1 for a perfect answer and 0 for no skill. "Hotspots hot again" is the share of the
earlier years' hotspot area that is a hotspot in 2021 too. A **good** heat map has
an R² of 0.5 or more and at least 20 clear mornings. **Fair** means an R² of 0.3 or more.

| City | Clear mornings | Of which in 2021 | Typical miss | R² | Hotspots hot again | Trust in the heat map |
|---|---|---|---|---|---|---|
| [Ahmedabad](ahmedabad) | 24 | 3 | 1.2 °C | 0.63 | 61% | good |
| [Bengaluru](bengaluru) | 27 | 3 | 1.3 °C | 0.42 | 42% | fair |
| [Chennai](chennai) | 16 | 3 | 1.3 °C | 0.44 | 44% | fair |
| [Delhi](delhi) | 22 | 3 | 1.3 °C | 0.47 | 74% | fair |
| [Hyderabad](hyderabad) | 28 | 5 | 1.1 °C | 0.54 | 55% | good |
| [Kolkata](kolkata) | 20 | 3 | 1.4 °C | 0.56 | 77% | good |
| [Mumbai](mumbai) | 28 | 3 | 1.7 °C | 0.62 | 79% | good |
| [Pune](pune) | 29 | 4 | 1.5 °C | 0.61 | 72% | good |

### Do brighter places really cool down?

This matters most for the plans. We took city cells that changed between the first two and the last
two years, and compared them with the average city cell. All cities together:

| Cells that became | How many | Really changed by | Our model said | Learning only said |
|---|---|---|---|---|
| only brighter | 1,170 | -0.31 °C | -0.43 °C | -0.21 °C |
| only darker | 887 | +0.41 °C | +0.33 °C | +0.19 °C |
| greener | 4,607 | -0.43 °C | -0.86 °C | -0.52 °C |
| less green | 5,828 | +0.07 °C | +0.37 °C | +0.21 °C |

Brightness, which is what white roofs change, works roughly as the model says. Greenery cools less
than it says, so the plans above count only 50% of the cooling from plants
and damp ground. Nothing here tests ponds.

City by city, as "real change / what our model said (number of cells)":

| City | Only brighter | Only darker | Greener | Less green |
|---|---|---|---|---|
| Ahmedabad | -0.09 / -0.38 °C (220) | +0.26 / +0.32 °C (248) | -1.18 / -1.26 °C (215) | -0.47 / +0.24 °C (562) |
| Bengaluru | -0.26 / -0.34 °C (173) | +0.97 / +0.38 °C (120) | -0.36 / -1.11 °C (849) | +0.34 / +0.57 °C (1,394) |
| Chennai | -0.15 / -0.60 °C (249) | +0.36 / +0.42 °C (230) | -0.20 / -0.62 °C (789) | +0.23 / +0.20 °C (1,041) |
| Delhi | +0.05 / -0.09 °C (59) | +0.64 / -0.21 °C (45) | -0.47 / -0.83 °C (1,559) | +0.37 / +0.65 °C (528) |
| Hyderabad | -0.28 / -0.28 °C (120) | +0.54 / +0.34 °C (80) | -0.57 / -1.07 °C (321) | -0.49 / -0.03 °C (832) |
| Kolkata | -1.21 / -0.86 °C (150) | +0.47 / +0.52 °C (34) | -0.00 / -0.46 °C (291) | +0.33 / +0.34 °C (582) |
| Mumbai | -0.34 / -0.35 °C (114) | -0.02 / +0.44 °C (78) | -0.53 / -0.93 °C (135) | +0.28 / +0.89 °C (273) |
| Pune | -0.20 / -0.06 °C (85) | +0.24 / +0.06 °C (52) | -0.66 / -0.86 °C (448) | -0.13 / +0.46 °C (616) |
