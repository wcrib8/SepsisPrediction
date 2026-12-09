# Semantics package (Deliverable 4): Semantics and representation, 15 pts

| File | What it holds |
|---|---|
| `ontology.md` | Concepts (stay, hour, measurement, variable, label, onset, model version, risk score, threshold, alert), relationships and cardinality, identity rules, time rules, label timeline, the three measurement states, units and valid values, concept-to-representation crosswalk, and open questions |
| `data_dictionary.csv` | All 44 clean-table columns: meaning, semantic class, kind, documented vs assumed unit, observed range after cleaning, % missing, when the value becomes available, valid range enforced, where it lives in each representation, notes. Module 4 wording is kept in `module04_safe_use_note` |
| `feature_dictionary.csv` | All 142 inputs of `lgbm_v1` plus `icu_hour` (used only in the sensitivity model): family, source column, definition, unit, % blank, and whether it uses only past and current hours |
| `representations.md` | SQLite schema, join tests, example queries, the feature-window table, and measured translation losses |
