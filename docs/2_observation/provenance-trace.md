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
## Updates for the final project (TODO)

- **Pipeline v2 note:** `src/cleaning.py` now also adds `patient_key` (patient_id + hospital) and sorts by it, so the clean table's checksum differs from the Module 3 value above. Record the new checksum in `data-source-manifest.yaml` and the registry.
- **Forward trace (TODO):** take the same row `p000001_A_h5` forward:
  clean row → feature-window row (which window values, which were forward-filled) → LightGBM risk score (model `M-002`, version) → alert yes/no at the recommended threshold → how it counts in the simulation → the recommendation in `docs/5_simulation_decision/decision.md`.
