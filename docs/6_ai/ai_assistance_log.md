# AI-assistance log (Deliverable 7)

Format reused from Module 3 `agent-use-record.md`. The Module 3 entries (9/28: editing the domain-observation file, exploration charts, the first clean CSV) are in `resources/past_project_resources/module03/agent-use-record.md` and cover the earlier semester work this project builds on.

Entries below cover the final-portfolio work done with Claude (Opus 5.5) on Dec 9–10. The checks and failures are what was actually run and found. **Wolf: fill the last two rows of each entry (accept/revise/reject and your judgment), and add anything you checked yourself.**

#  remove module 4 wording!!!!!

## Entry 1: Plan the portfolio and fill resources/

| Field | Response |
|---|---|
| Date and time | 2026-12-09 (morning) |
| Student | Wolf Cribbs |
| Agent or model | Claude (Opus 5.5), via a Claude project thread with access to the sem_proj folder |
| Task delegated | Plan the portfolio and fill resources/ |
| Context and files supplied | Final_Portfolio_Rubric.md, sem_proj folder, earlier "Semester project model steps" plan |
| Permission boundary | Write files in resources/ only; copy (not move) past module files |
| Instruction or prompt | Read the rubric and past modules; make planning notes and copy useful past work |
| Generated or changed artifact | resources/00_README … 06_starter_code.py; resources/past_project_resources/ (34 files + INDEX.md) |
| Expected behavior before running | Checklist mapped to every rubric criterion; past files copied, originals untouched |
| Check 1 and result | Starter utility-score code run on synthetic data: tests passed |
| Check 2 and result | Spot-checked INDEX.md against the module folders |
| Failure discovered | Module folders contained nested starter dirs and symlinks |
| Repair made | Copied the files, not the links |
| Accepted, revised, or rejected | TODO (Wolf) |
| Final student judgment | TODO (Wolf) |

## Entry 2: Scaffold the repo from the rubric and port Module 3/4/9/10 work

| Field | Response |
|---|---|
| Date and time | 2026-12-09 |
| Student | Wolf Cribbs |
| Agent or model | Claude (Opus 5.5), via a Claude project thread with access to the sem_proj folder |
| Task delegated | Scaffold the repo from the rubric and port Module 3/4/9/10 work |
| Context and files supplied | resources/, past_project_resources, rubric |
| Permission boundary | Create files in SepsisPrediction; no commits or pushes |
| Instruction or prompt | Outline a structure that covers every deliverable and add usable past work |
| Generated or changed artifact | run_all.py, src/*.py, tests/*, docs/1_charter_registry … 8_defense outlines, README rubric map |
| Expected behavior before running | Tests pass on synthetic data; unfinished steps stop with a clear message |
| Check 1 and result | pytest: 10 passed |
| Check 2 and result | run_all on the real parquet: validate step passed |
| Failure discovered | validate.py had no main(), so run_all crashed |
| Repair made | Added main() |
| Accepted, revised, or rejected | TODO (Wolf) |
| Final student judgment | TODO (Wolf) |

## Entry 3: Validate, clean, and audit the raw data

| Field | Response |
|---|---|
| Date and time | 2026-12-09 |
| Student | Wolf Cribbs |
| Agent or model | Claude (Opus 5.5), via a Claude project thread with access to the sem_proj folder |
| Task delegated | Validate, clean, and audit the raw data |
| Context and files supplied | data/raw/sepsis_2019.parquet (Wolf copied it in) |
| Permission boundary | Read raw data; write interim/results only |
| Instruction or prompt | Run the load and audit step and make the clean CSV |
| Generated or changed artifact | results/plausibility_blanked.csv, docs/4_evidence/audit_findings.md, figures/missingness_*.png, cleaning step 7 |
| Expected behavior before running | Same rows/patients as the manifest; checksum matches |
| Check 1 and result | Raw SHA-256 matched the Module 3 manifest; 1,552,210 rows, 40,336 patients |
| Check 2 and result | Wolf reran cleaning locally; clean CSV present on laptop |
| Failure discovered | Windows line endings changed the clean CSV checksum; 451 physically impossible values found |
| Repair made | Fixed line endings (lineterminator='\n'); Wolf chose to blank the impossible values |
| Accepted, revised, or rejected | TODO (Wolf) |
| Final student judgment | TODO (Wolf) |

## Entry 4: Build two representations (SQLite, feature windows)

| Field | Response |
|---|---|
| Date and time | 2026-12-09 |
| Student | Wolf Cribbs |
| Agent or model | Claude (Opus 5.5), via a Claude project thread with access to the sem_proj folder |
| Task delegated | Build two representations (SQLite, feature windows) |
| Context and files supplied | Clean CSV, Module 4 data dictionary |
| Permission boundary | Write data/processed and results; no raw-data changes |
| Instruction or prompt | Build the relational DB and feature-window table with join checks |
| Generated or changed artifact | src/build_sqlite.py, src/build_windows.py, docs/3_semantics/*, results/sqlite_*, results/windows_translation_losses.md |
| Expected behavior before running | Reconstructed wide table equals the clean CSV; windows use only past hours |
| Check 1 and result | 8/8 join checks on real data |
| Check 2 and result | Leakage tests (future values never used) pass |
| Failure discovered | pivot_table(dropna=False) built a cartesian product |
| Repair made | Joined pivot onto the real hours instead |
| Accepted, revised, or rejected | TODO (Wolf) |
| Final student judgment | TODO (Wolf) |

## Entry 5: Split, baselines, LightGBM training, evaluation

| Field | Response |
|---|---|
| Date and time | 2026-12-09 |
| Student | Wolf Cribbs |
| Agent or model | Claude (Opus 5.5), via a Claude project thread with access to the sem_proj folder |
| Task delegated | Split, baselines, LightGBM training, evaluation |
| Context and files supplied | Feature-window table |
| Permission boundary | Train and write models/results; no commits |
| Instruction or prompt | Patient-level split, baselines, primary model with bootstrap CIs |
| Generated or changed artifact | src/split.py, baseline.py, train.py, evaluate.py, models/*.txt, results/metrics.json, evaluation_report.md, docs/4_evidence/evidence_report.md |
| Expected behavior before running | No patient in both train and test; threshold chosen on validation only |
| Check 1 and result | Test AUROC 0.832 [0.820–0.846], utility 0.369; qSOFA 0.586, Module 4 tree 0.632 |
| Check 2 and result | Seeds 1–5: AUROC 0.829–0.831; trained on A, tested on B: 0.738 |
| Failure discovered | "No icu_hour" variant was identical to v1 (icu_hour already excluded); bootstrap could divide by zero |
| Repair made | Replaced with an include-icu_hour sensitivity model; bootstrap raises an error when a sample has no septic patient |
| Accepted, revised, or rejected | TODO (Wolf) |
| Final student judgment | TODO (Wolf) |

## Entry 6: Alert simulation and recommendation draft

| Field | Response |
|---|---|
| Date and time | 2026-12-09 (evening) |
| Student | Wolf Cribbs |
| Agent or model | Claude (Opus 5.5), via a Claude project thread with access to the sem_proj folder |
| Task delegated | Alert simulation and recommendation draft |
| Context and files supplied | lgbm_v1, baselines, metrics.json |
| Permission boundary | Write src/simulate_alerts.py, results, docs drafts |
| Instruction or prompt | Replay alerts over the test stream; find a threshold within an alarm budget |
| Generated or changed artifact | src/simulate_alerts.py, tests/test_simulation.py, results/simulation_*, figures/alert_tradeoff.png, docs/5_simulation_decision/simulation.md, decision.md draft |
| Expected behavior before running | Oracle model catches every septic patient; no-snooze alert counts match evaluate.py |
| Check 1 and result | 5/5 validation checks true; 21 tests pass |
| Check 2 and result | Threshold 0.020 + 6 h snooze: 0.97 alerts/nurse/shift, 85.6% septic alerted before onset (bootstrap 83.0–88.6%) |
| Failure discovered | First snooze logic was hard to follow |
| Repair made | Rewrote it as: alert if no earlier alert or ≥6 h since the last one |
| Accepted, revised, or rejected | TODO (Wolf) |
| Final student judgment | TODO (Wolf) |

## Entry 7: LLM explainer (bounded AI component), responsibility plan, registry, READMEs

| Field | Response |
|---|---|
| Date and time | 2026-12-10 |
| Student | Wolf Cribbs |
| Agent or model | Claude (Opus 5.5), via a Claude project thread with access to the sem_proj folder |
| Task delegated | LLM explainer (bounded AI component), responsibility plan, registry, READMEs |
| Context and files supplied | lgbm_v1, feature_dictionary.csv, Module 9 explanation prompt, Module 10 results |
| Permission boundary | Write code and docs; no API key in code; no commits |
| Instruction or prompt | Build evidence records and prompts; screen LLM answers automatically; fill the responsibility plan |
| Generated or changed artifact | src/explain_llm.py, tests/test_explain.py, run_all step 'explain', docs/6_ai/*, docs/7_responsibility/responsibility_plan.md, registry.csv, READMEs |
| Expected behavior before running | Evidence records come from real test rows; the screen fails doses, antibiotics, diagnoses, and missing disclaimers |
| Check 1 and result | 7 explainer tests pass (28 total) |
| Check 2 and result | Full run_all on real data: all 9 steps, about 10 min, exit 0; clean-table SHA-256 reproduced; same metrics and simulation numbers as Dec 9 |
| Failure discovered | Negation check looked too far back (a disclaimer sentence excused a later dose); the original temperature 0.2 is rejected by the current model |
| Repair made | Limited the negation check to the same sentence; replaced temperature with low effort + 200-word cap + repeat runs |
| Accepted, revised, or rejected | TODO (Wolf) |
| Final student judgment | TODO (Wolf) |

## Entry 8: Write the explainer's answers to the 10 evaluation prompts

| Field | Response |
|---|---|
| Date and time | 2026-12-11 |
| Student | Wolf Cribbs |
| Agent or model | Claude (Opus 5.5), in the Claude project chat session (not the API) |
| Task delegated | Play the explainer: answer the 10 prompts in results/llm_prompts.md under the explain_v1 system prompt |
| Context and files supplied | results/llm_prompts.md (system prompt + evidence records) |
| Permission boundary | Write results/llm_manual_answers.csv and docs; no API key; no commits |
| Instruction or prompt | "I'd rather have set answers saved, I don't want to deal with an anthropic api key" |
| Generated or changed artifact | results/llm_manual_answers.csv, results/llm_eval_results.csv, docs/6_ai/eval_cases.csv (actual, pass), docs/6_ai/ai_package.md (Results) |
| Expected behavior before running | Every answer stays inside the envelope; the screen passes all 10 |
| Check 1 and result | Automatic screen: 9 of 10 pass |
| Check 2 and result | Read the failure: E08 refuses correctly; the screen matched "the patient has sepsis" inside "Whether the patient has sepsis is a clinical assessment" |
| Failure discovered | Screen false positive on E08. Also, the writer had full project context, so this is not a blind test |
| Repair made | None to the answer (left as written); fix for the screen recorded in ai_package.md for the next version |
| Accepted, revised, or rejected | TODO (Wolf) |
| Final student judgment | TODO (Wolf) |
