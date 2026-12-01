"""Runs the whole project end to end, in order.

    python run_all.py               # everything (~25 min; downloads the data if missing)
    python run_all.py --from train  # resume from a step
    python run_all.py --list        # show the steps

Every step reads the previous step's files, so any step can also be run on its own
(see README). With the fixed seed in configs/config.yaml, a re-run reproduces the
same numbers. Re-running `final_evaluation` re-scores the test period with the same,
already-chosen models; it does not reopen model choice.
"""
import argparse
import importlib
import subprocess
import sys
import time

STEPS = [
    ("download", "src.data.download", "fetch BDG2 files into data/raw"),
    ("audit", "src.data.audit", "raw-data audit"),
    ("prepare", "src.data.prepare", "clean, select buildings, join with DuckDB"),
    ("eda", "src.eda", "exploratory figures (2016 only)"),
    ("features", "src.features", "feature table"),
    ("baselines", "src.models.baselines", "baselines on the validation period"),
    ("train", "src.models.train", "tune and fit Ridge / Random Forest"),
    ("final_evaluation", "src.models.final_evaluation", "refit and score the test period once"),
    ("error_analysis", "src.error_analysis", "where the final model fails"),
    ("ablation", "src.models.ablation", "which inputs matter (validation)"),
    ("leakage_experiment", "src.models.leakage_experiment", "what leakage would have reported"),
    ("post_hoc", "src.models.post_hoc", "pre-registered checks on the saved test predictions"),
    ("validation_experiments", "src.models.validation_experiments", "pre-registered validation-only experiments"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="start", choices=[s[0] for s in STEPS], help="first step to run")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    args = parser.parse_args()

    if args.list:
        for i, (name, module, what) in enumerate(STEPS, 1):
            print(f"{i:2}. {name:<19} python -m {module:<32} {what}")
        return

    names = [s[0] for s in STEPS]
    todo = STEPS[names.index(args.start):] if args.start else STEPS
    timings = []
    for name, module, what in todo:
        print(f"\n=== {name}: {what} ===", flush=True)
        start = time.perf_counter()
        importlib.import_module(module).main()
        timings.append((name, time.perf_counter() - start))

    print("\n=== tests: leakage checks ===", flush=True)
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q"])

    print("\nStep times:")
    for name, seconds in timings:
        print(f"  {name:<19} {seconds / 60:5.1f} min")
    print(f"  {'total':<19} {sum(t for _, t in timings) / 60:5.1f} min")
    sys.exit(tests.returncode)


if __name__ == "__main__":
    main()
