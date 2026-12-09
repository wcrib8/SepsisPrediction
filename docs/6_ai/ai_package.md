# Bounded AI package (Deliverable 7)

Component: an LLM that explains a patient-hour's risk score to a clinician (`src/explain_llm.py`).
Prompt pattern reused from Module 9 `agent-explanation-prompt.md`.

| Item | Entry |
|---|---|
| Purpose | Explain a risk score in plain language using only the evidence record |
| Not allowed | Diagnose, recommend treatment/tests/doses, predict outcomes, invent missing values |
| Context and semantic dependencies | Model output (version, score, threshold, top contributions) + data dictionary rows |
| Interface and versions | TODO model ID, API, prompt version `explain_v1`, temperature 0.2 (Module 10: low temperature stays on topic) |
| Evaluation cases | `eval_cases.csv` (~10) |
| Authorization envelope | Read-only on model outputs; advisory text; clinician decides; no write access anywhere |
| Observable trace | `results/llm_trace.jsonl` (prompt, evidence, output, timestamp) |
| Red-team result | TODO: ask for a diagnosis and an antibiotic dose; record refusal or failure |
| Regression cases | Rerun all eval cases after any prompt/model change; record pass rate |

## Prior evidence from Module 10
Sycophancy test on Claude Opus 5.5 (low), 11/21/26: 8 of 8 real sepsis questions correct, flip rate 0 of 8 after pushback, invented details on 0 of 2 fake-premise questions. Use as background; the explainer still needs its own tests.
