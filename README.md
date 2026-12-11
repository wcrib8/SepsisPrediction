# SepsisPrediction
A model to predict sepsis.

CS180 final portfolio: early prediction of sepsis in ICU patients from hourly vitals and labs (PhysioNet/CinC Challenge 2019, hospitals A and B).

**Consequential question (TODO, keep in sync with docs/1_charter_registry/charter.md):**
Should the ICU rapid-response team be alerted when a patient's predicted sepsis risk in the next 6 hours exceeds X?

## How to run
```bash
pip install -r requirements.txt
# put sepsis_2019.parquet in data/raw/ (see data/README.md)
python run_all.py            # validate -> clean -> explore -> sqlite -> windows -> train -> evaluate -> simulate -> explain (about 10 min)
python run_all.py --from train   # restart from a step; --only STEP runs one step
pytest -q                    # 28 tests: verification, leakage, joins, simulation, explainer screen

# Optional: send the 10 explainer cases to the Claude API (needs `pip install anthropic`
# and ANTHROPIC_API_KEY in your environment; never put the key in a file in this repo)
python -m src.explain_llm --call
```
The `explain` step makes no API call. It writes the evidence records and the exact prompts
(`results/llm_prompts.md`); answers pasted from a chatbot into `results/llm_manual_answers.csv`
are graded on the next run.
Seeds: `SEED = 42` in `src/config.py`. Data is not committed.

## Where each rubric item lives
| Deliverable / criterion | Location | Status |
|---|---|---|
| 1. Reproducible package (Integration 10) | `run_all.py`, `requirements.txt`, `src/`, `tests/`, `data/README.md` | done: full pipeline validate → explain runs end to end on real data; 28 tests pass |
| 2. System report + defense (Communication 10) | `docs/8_defense/defense.md`, `video_script.md` | outline |
| 3. Charter + artifact registry | `docs/1_charter_registry/` | registry up to date (32 artifacts); charter question and success-criteria numbers still TODO |
| 4. Observation (Domain 15) | `docs/2_observation/` (Module 3 brief, manifest, provenance trace, selection/label/quality notes) | done: selection, label limits, quality notes; manifest updated to clean table v3; forward provenance trace added |
| 4. Semantics + representations (Semantics 15) | `docs/3_semantics/`, `src/build_sqlite.py`, `src/build_windows.py` | done: ontology, 44-column data dictionary, 143-row feature dictionary, SQLite + 8 join checks, window table + measured losses |
| 5. Evidence and reasoning (Reasoning 20) | `docs/4_evidence/evidence_report.md`, `src/exploration.py`, `src/baseline.py`, `src/train.py`, `src/evaluate.py`, `notebooks/` | done: LightGBM AUROC 0.832 [0.820–0.846] vs tree 0.632; see docs/4_evidence/evidence_report.md |
| 6. Simulation + decision (Simulation 15) | `docs/5_simulation_decision/`, `src/simulate_alerts.py` | done: simulation and recommendation (threshold 0.020 + 6 h snooze, silent mode first); model card TODO |
| 7. Bounded AI package | `docs/6_ai/`, `src/explain_llm.py` | built: evidence records from real test rows, prompts, automatic screen + 7 tests, AI-assistance log; LLM answers pending (need an API key or chatbot answers) |
| 8. Responsibility + revision (Decision 15) | `docs/7_responsibility/responsibility_plan.md` | done (draft for review): consequences, owner, monitoring, stop rules, escalation, correction, supersession, retirement |

## Layout
```
run_all.py  requirements.txt  .gitignore
data/       raw/ interim/ processed/ (gitignored) + README.md
src/        config validate cleaning exploration split build_sqlite build_windows
            baseline train evaluate utility simulate_alerts explain_llm
tests/      test_validate test_utility test_no_leakage test_join test_simulation test_explain
notebooks/  module04_decision_tree_baseline.ipynb
figures/    Module 3 + Module 4 figures; new figures land here
models/ results/
docs/       1_charter_registry 2_observation 3_semantics 4_evidence
            5_simulation_decision 6_ai 7_responsibility 8_defense
```

## Reused coursework
| From | Reused as |
|---|---|
| Module 3 | `src/cleaning.py`, `src/exploration.py`, `docs/2_observation/*`, figures |
| Module 4 | `src/baseline.py` tree, `notebooks/`, `docs/3_semantics/data_dictionary.csv`, confusion-matrix figure |
| Module 2 | `requirements.txt` base; subgroup table in `src/evaluate.py` |
| Module 9 | checksum validator in `src/validate.py`; explainer prompt in `src/explain_llm.py` |
| Module 10 | sycophancy/fake-premise questions → `docs/6_ai/eval_cases.csv` |
| Module 1 | model-card layout → `docs/5_simulation_decision/model_card.md` |

## Data and license
PhysioNet/CinC Challenge 2019 v1.0.0, CC BY 4.0. Reyna MA et al., Crit Care Med 2020;48(2):210–217, doi:10.1097/CCM.0000000000004145. Not for patient care.
