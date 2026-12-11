# Provenance Trace

- Analysis-ready row identifier: `row_id = p000001_A_h5`(patient_id=p000001, hospital=A, icu_hour=5)
- Analysis file and checksum: `analysis/sepsis_2019_clean.csv`, SHA-256 `083ABA6E34AA7A217C6709B0F8DB2264FD13B4DB6ED2922FF42AD8D40C31EEF1`
- Transformation step(s): from `src/cleaning.py` — (1) dropped exact duplicates (none removed), (2) renamed columns to snake_case (e.g., `HR` -> `heart_rate`, `Gender` -> `gender`), (3) recoded `Gender` 0 -> "female", (4) `Unit1`/`Unit2` both NaN for this row -> `icu_unit` = "unknown", (5) added `row_id` = patient_id + hospital + "h" + icu_hour = "p000001_A_h5", (6) sorted rows by patient_id, icu_hour. No vital or lab values were changed, imputed, or dropped for this row.
- Staging record identifier: none — the pipeline has no separate staging step; `src/cleaning.py` transforms `raw/` directly into `analysis/` in one pass.
- Raw artifact and checksum: `raw/sepsis_2019.parquet`, SHA-256 `058E17393DFD8D3E2621DBDB4A10C866CD8F271C49BA6B7E21EA09E580125D66`, raw row index 274507 (patient_id=p000001, hospital=A, ICULOS=5)
- Retrieval time and request or file identifier: retrieved 2026-09-28 18:15:00 UTC from https://physionet.org/content/challenge-2019/1.0.0/#files-panel (see `data-source-manifest.yaml`)
- Accountable source producer: PhysioNet/CinC 2019 Challenge organizers, using de-identified ICU data from Beth Israel Deaconess Medical Center ("Hospital A") and Emory University Hospital ("Hospital B")
- Observation process represented: the 5th hour of this patient's ICU stay at Hospital A — an hourly snapshot of whichever vitals and labs were recorded/ordered during that hour by clinical staff and monitoring equipment (here: heart rate, O2 saturation, systolic BP, mean arterial pressure, respiration rate, and FiO2 were recorded; temperature, diastolic BP, and all labs were not ordered/recorded that hour).
- Assumptions or unresolved breaks in the chain: assumes PhysioNet's documented encoding of `Gender` (1=male, 0=female) is correct, since this is not independently verifiable from the file itself; assumes `patient_id` + `hospital` + `ICULOS` uniquely identifies a raw row (confirmed for this row, not exhaustively checked for the full dataset); exact collection date/time for this specific patient-hour is not available since PhysioNet does not publish per-record timestamps (only de-identified relative hours).

---
## Updates for the final project

- **Clean table v3:** `src/cleaning.py` now also adds `patient_key` (patient_id + hospital), sorts by it,
  and blanks 451 physically impossible values (step 7). The clean table is now
  `data/interim/sepsis_2019_clean.csv`, SHA-256 `42926D979604E0DD2A27CDFF2B38DF596CB23B8620F7420872F3AC2DE808AD32`
  (recorded in `data-source-manifest.yaml` and registry `D-002`; reproduced by the Dec 10 full run).
  Row `p000001_A_h5` had no impossible values, so its contents are unchanged from the trace above.

## Forward trace of `p000001_A_h5` (Dec 10 run)

| Stage | What happens to this row | Artifact |
|---|---|---|
| Clean row | Heart rate 103, O2 sat 88.5, FiO2 0.28 recorded this hour; temperature, diastolic BP and all labs blank | `D-002` |
| SQLite | One `hour` row plus one `observation` row per recorded variable; the wide row rebuilds exactly (join checks) | `D-003` |
| Feature-window row | Uses hours 1–5 only. `heart_rate_mean6` = 94.75, `o2_sat_min6` = 88.5, `fio2_hours_since` = 0; temperature and lactate stay blank (never recorded yet), with `*_hours_since` blank | `D-004` |
| Split | Patient `p000001_A` is in the **fit** (training) set, not validation or test | `src/train.py` (seed 42) |
| Score | `lgbm_v1` gives 0.031. Largest contributions (log-odds): `fio2_hours_since` +0.64 (FiO2 charted this hour), `o2_sat_min6` +0.18, `hosp_admit_time` +0.17 | `M-002` |
| Alert | 0.031 ≥ 0.020, so this hour is above the recommended threshold. With the 6-hour snooze, this patient would alert at ICU hours 2, 8 and 45 of 54 | `S-001` rule |
| Outcome | The patient never becomes septic (`sepsis_label` 0 in all 54 hours), so these would be **false alarms** | |
| Simulation and decision | Not counted: the simulation replays test patients only, and this is a training patient. It is the kind of alert behind the 0.30 PPV and the 39.7% of non-septic patients alerted, which `decision.md` and the responsibility plan weigh | `results/simulation_report.md`, `DOC-002`, `DOC-003` |
