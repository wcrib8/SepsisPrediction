"""Bounded AI component: LLM that explains a risk score to a clinician.

Prompt pattern from Module 9 `agent-explanation-prompt.md`. Envelope: explain
only from the evidence record; never diagnose, recommend treatment, or dose.
See docs/6_ai/ai_package.md. Evaluation / red-team cases: docs/6_ai/eval_cases.csv.
Log every call to results/llm_trace.jsonl. Use a low temperature (Module 10
finding: low temperature stays on topic).
TODO: choose the model/API, implement call_llm(), never commit API keys
(read the key from an environment variable).
"""
import json

SYSTEM_PROMPT = (
    "Explain why the supplied sepsis model gave the supplied ICU patient-hour its "
    "risk score. Use only the attached evidence record (model version, risk score, "
    "threshold, top feature contributions, and the data dictionary entries for those "
    "features). Name the model version. Do not diagnose, recommend treatment, tests, "
    "or doses, or predict outcomes beyond the score. If a value was carried forward "
    "or missing, say so. If the evidence is insufficient or inconsistent, identify the "
    "problem instead of filling the gap. End with: 'This score supports, and does not "
    "replace, clinical judgment.'"
)


def build_evidence_record(row_id, model_version, score, threshold, contributions, dictionary_rows):
    return {"row_id": row_id, "model_version": model_version, "risk_score": round(float(score), 3),
            "threshold": threshold, "alert": bool(score >= threshold),
            "top_contributions": contributions, "dictionary": dictionary_rows}


def build_messages(evidence: dict, clinician_question: str):
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Evidence record:\n{json.dumps(evidence, indent=2)}\n\n"
                                        f"Question: {clinician_question}"}]


def call_llm(messages):
    raise NotImplementedError("TODO: call your chosen LLM with temperature ~0.2 and log the trace")
