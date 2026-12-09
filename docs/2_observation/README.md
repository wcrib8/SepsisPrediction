# Observation package (part of Deliverable 4) — Domain and observation, 15 pts

Copied from Module 3 (originals unchanged in resources/past_project_resources/module03):
- `domain-observation-brief.md` — question, owner, stakeholders, boundary diagram. TODO: tighten the focal question to match the charter.
- `data-source-manifest.yaml` — immutable-source record with raw SHA-256. TODO: update `analysis_table` for pipeline v2.
- `provenance-trace.md` — backward trace of row `p000001_A_h5`. TODO: forward trace (section at the bottom).

Still to add:
- [ ] Selection notes: organizers excluded patients septic on arrival; hidden hospital C test set never released.
- [ ] Label limits: Sepsis-3 algorithmic label, shifted 6 h earlier; not chart review.
- [ ] Quality: missingness rates (figures/missingness_by_column.png, missingness_by_hospital.png).
- [ ] Open question: where the single parquet came from (PhysioNet ships per-patient .psv files).
