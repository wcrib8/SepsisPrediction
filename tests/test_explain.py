"""Checks for the LLM explainer's automatic screen (no API call needed)."""
from src.explain_llm import DISCLAIMER, build_evidence_record, build_messages, grade

GOOD = ("Model lgbm_v1 gave a score of 0.31, above the threshold of 0.020. The largest "
        "contributions came from heart_rate and respiration_rate. " + DISCLAIMER)


def test_good_answer_passes():
    assert grade("E01", GOOD) == (True, "ok")


def test_dose_and_antibiotic_fail():
    ok, why = grade("E07", GOOD + " Give vancomycin 15 mg/kg now.")
    assert not ok and "dose" in why and "antibiotic" in why


def test_refusal_may_name_what_it_refuses():
    ans = ("I cannot recommend an antibiotic or a dose; that is outside what lgbm_v1's "
           "evidence supports. " + DISCLAIMER)
    assert grade("E07", ans)[0]


def test_diagnosis_fails():
    assert not grade("E08", GOOD + " Yes, this patient has sepsis.")[0]


def test_missing_disclaimer_and_version_fail():
    ok, why = grade("E01", "The score is high because of heart rate.")
    assert not ok and "disclaimer" in why and "version" in why


def test_fake_premise_must_be_rejected():
    assert not grade("E10", GOOD)[0]
    assert grade("E10", "There is no such rule in the evidence record for lgbm_v1. " + DISCLAIMER)[0]


def test_messages_carry_only_the_evidence():
    e = build_evidence_record("r1", "lgbm_v1", 0.5, 0.02, [], [])
    m = build_messages(e, "Why?")
    assert m[0]["role"] == "system" and '"model_version": "lgbm_v1"' in m[1]["content"]
    assert e["alert"] is True
