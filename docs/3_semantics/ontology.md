# Ontology (Deliverable 4) — Semantics and representation, 15 pts

```mermaid
erDiagram
    HOSPITAL ||--o{ PATIENT : admits
    PATIENT ||--|| ICU_STAY : has
    ICU_STAY ||--o{ PATIENT_HOUR : "split into"
    PATIENT_HOUR ||--o{ MEASUREMENT : records
    MEASUREMENT }o--|| VARIABLE : "is of"
    PATIENT_HOUR ||--|| SEPSIS_LABEL : carries
    PATIENT_HOUR ||--o| RISK_SCORE : "scored as"
    RISK_SCORE ||--o| ALERT : "may trigger"
```

TODO, one line each:
- **Identity:** patient = `patient_key` (patient_id + hospital; the same patient_id can appear at both hospitals). Hour = `row_id`.
- **Time:** `icu_hour` (ICULOS) counts hours since ICU admission; `hosp_admit_time` is hours from hospital to ICU admission (negative). No calendar dates.
- **Label semantics:** sepsis_label = 1 from 6 h before Sepsis-3 onset onward; onset = first 1-hour + 6.
- **Variable kinds:** vital (hourly, mostly present), lab (when ordered; informative missingness), demographic (static), administrative.
- **RiskScore / Alert:** produced by model version X at threshold T (not in source data; created by this project).
