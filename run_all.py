"""
Run the whole project from maps to plan.

    python run_all.py              uses the prepared data in data/
    python run_all.py --download   downloads fresh data first (step 1)
"""

import sys

import step1_download_data
import step2_map_heat
import step3_train_model
import step4_find_drivers
import step5_test_cooling
import step6_make_plan


def main():
    steps = [step2_map_heat, step3_train_model, step4_find_drivers,
             step5_test_cooling, step6_make_plan]
    if "--download" in sys.argv:
        steps.insert(0, step1_download_data)
    for step in steps:
        title = step.__name__.replace("_", " ").capitalize()
        print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")
        step.main()


if __name__ == "__main__":
    main()
