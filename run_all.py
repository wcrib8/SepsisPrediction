"""Single entry point: python run_all.py [--from STEP] [--only STEP]

Runs every pipeline step in order. Steps that are still TODO stop the run with
a clear message instead of producing partial results.
"""
import argparse
import importlib
import sys

STEPS = [
    ("validate", "src.validate"),        # controlled failure on missing/changed raw data
    ("clean", "src.cleaning"),           # Module 3 pipeline
    ("explore", "src.exploration"),      # exploratory audit + figures
    ("sqlite", "src.build_sqlite"),      # representation 1 (relational)
    ("windows", "src.build_windows"),    # representation 2 (feature windows)
    ("train", "src.train"),              # primary model
    ("evaluate", "src.evaluate"),        # held-out metrics + bootstrap CIs
    ("simulate", "src.simulate_alerts"),  # alert replay, tradeoffs, recommendation
    ("explain", "src.explain_llm"),      # LLM explainer: evidence records + prompts (API call optional)
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", choices=[s for s, _ in STEPS])
    ap.add_argument("--only", choices=[s for s, _ in STEPS])
    args = ap.parse_args()
    names = [s for s, _ in STEPS]
    todo = STEPS
    if args.only:
        todo = [s for s in STEPS if s[0] == args.only]
    elif args.start:
        todo = STEPS[names.index(args.start):]
    for name, module in todo:
        print(f"\n=== {name} ===")
        try:
            importlib.import_module(module).main()
        except NotImplementedError as e:
            sys.exit(f"Step '{name}' is not implemented yet: {e}")


if __name__ == "__main__":
    main()
