# Representations and translation losses (Deliverable 4)

## Representation 1 — relational (SQLite) — `src/build_sqlite.py` (TODO)
Tables: `patient`, `hour`, `observation` (long), `variable`. Keys and schema in the module docstring.
Example queries (TODO, 3–4): lab-draw frequency per patient; sepsis rate by icu_unit; hours before first label.
Join tests: `tests/test_join.py`.

## Representation 2 — feature-window table — `src/build_windows.py` (done)
One wide row per patient-hour: forward-filled last values, `_measured` flags, 6-h mean/min/max and 1-h change for vitals, shock index, pulse pressure.

## What each representation loses (fill in with numbers)
| Loss | Where | Why it matters |
|---|---|---|
| Forward-fill invents values between lab draws | windows | A lactate from 20 h ago looks current. `_measured` flags make it visible |
| Exact timing of measurements within an hour | both (source is hourly binned) | Cannot order events within an hour |
| Window stats drop the shape of the trajectory | windows | Two different trends can have the same mean |
| Age capped at 100 for ≥ 90 | source | Oldest patients indistinguishable |
| Unit1/Unit2 both missing → `unknown` | cleaning | TODO: % of rows |
| Long table drops missing cells entirely | relational | "Not measured" becomes absence of a row; must be reconstructed |
| Unit doubts (Lactate mg/dL vs mmol/L; Magnesium "mmol/dL") | dictionary | TODO: observed ranges + assumed unit |
