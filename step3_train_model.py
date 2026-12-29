"""
Step 3: teach the model, and test it on places and days it never saw.

    python step3_train_model.py

Takes about a minute, because the test trains every model five times.
"""

import joblib

import settings
from heat import exam, files, maps, physics
from heat.model import HeatModel, minus_day_average
from heat.table import build_table


def show_physics(model):
    print("\nNumbers the physics formula settled on:")
    for name, value in zip(physics.UNKNOWNS, model.physics_numbers):
        low, high = physics.UNKNOWNS[name][1:]
        stuck = "   <- at the edge of its range" if min(value - low, high - value) < 1e-3 else ""
        print(f"  {name:20s} {value:7.3f}   allowed {low} to {high}{stuck}")


def draw_guess_and_truth(table, answers, path):
    """Two dimensional histogram: every point on the diagonal is a perfect answer."""
    test = table["date"].str.startswith(str(settings.TEST_YEAR))
    truth = minus_day_average(table["surface_temp"], table["date"])[test]
    guess = answers.loc[test, "physics + learning"]
    figure, axis = maps.plt.subplots(figsize=(6.4, 6))
    picture = axis.hexbin(truth, guess, gridsize=70, extent=(-18, 12, -18, 12), mincnt=1,
                          cmap=maps.COOL, bins="log")
    axis.plot([-18, 12], [-18, 12], color=maps.SOFT_INK, linewidth=1)
    axis.set_xlabel("Measured by the satellite (°C above or below the city average)")
    axis.set_ylabel("Predicted by the model (°C)")
    axis.set_title(f"Predictions for {settings.TEST_YEAR}, a year the model never saw", pad=12)
    figure.colorbar(picture, ax=axis, label="Cells (log scale)", fraction=0.04).outline.set_visible(False)
    maps.finish(figure, "Each cell was also hidden while learning. The line marks perfect answers.", path)


def main():
    table = build_table(files.load_scenes(), files.load_city_layers(), files.load_weather())
    print(f"{len(table):,} rows: one for each clear cell on each of {table['date'].nunique()} days.")

    print("\nExam: five rounds with hidden blocks ...")
    answers = exam.take_exam(table)
    card = exam.report_card(table, answers)
    card.round(3).to_csv(files.output_path("model_scores.csv"), index=False)
    print("\nWHERE is it hot? (miss in degrees C, smaller is better)")
    print(card.round(2).to_string(index=False))

    ours, plain = exam.day_exam(table)
    print(f"\nHOW HOT is the whole city on an unseen day? Typical miss {ours:.1f} C "
          f"(always guessing the average day: {plain:.1f} C).")

    changes = exam.places_that_changed(table, answers, 2018, 2020)
    changes.round(3).to_csv(files.output_path("real_changes.csv"), index=False)
    print("\nREAL CHANGES from 2018 to 2020 (degrees C, compared with the average city cell):")
    print(changes.round(2).to_string(index=False))

    # The model we keep learns from all places, but still not from the test year.
    old_days = ~table["date"].str.startswith(str(settings.TEST_YEAR))
    model = HeatModel().fit(table[old_days])
    joblib.dump(model, files.output_path("model.joblib"))
    show_physics(model)

    print()
    draw_guess_and_truth(table, answers, files.output_path("3_model_test.png"))


if __name__ == "__main__":
    main()
