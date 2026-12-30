"""
Run the whole project, from maps to plan.

    python run_all.py                    the city chosen in settings.py
    python run_all.py delhi              another city
    python run_all.py delhi mumbai       a few cities, one after the other
    python run_all.py all                every city, then the comparison (step 7)

Add --download to fetch fresh data first (step 1). You need that for a new city.
"""

import sys

import settings
import step1_download_data
import step2_map_heat
import step3_train_model
import step4_find_drivers
import step5_test_cooling
import step6_make_plan
import step7_compare_cities


def cities_asked_for(words):
    if "all" in words:
        return list(settings.CITIES)
    unknown = [word for word in words if word not in settings.CITIES]
    if unknown:
        raise SystemExit(f"I do not know {unknown[0]}. Choose from: {', '.join(settings.CITIES)}, all")
    return words or [settings.CITY]


def run(step):
    title = step.__name__.replace("_", " ").capitalize()
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}", flush=True)
    step.main()


def main():
    words = [word.lower() for word in sys.argv[1:]]
    download = "--download" in words
    cities = cities_asked_for([word for word in words if word != "--download"])

    steps = [step2_map_heat, step3_train_model, step4_find_drivers,
             step5_test_cooling, step6_make_plan]
    if download:
        steps.insert(0, step1_download_data)
    for city in cities:
        settings.CITY = city   # every step looks this up when it starts
        print(f"\n\n>>> {settings.CITIES[city]['name']}")
        for step in steps:
            run(step)
    if "all" in words:
        run(step7_compare_cities)


if __name__ == "__main__":
    main()
