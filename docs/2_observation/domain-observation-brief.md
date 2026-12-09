# Domain and Observation Brief

Keep the completed brief to two pages or fewer, excluding the boundary diagram.

- Focal question: Can early, hour-by-hour changes in a hospitalized patient's vital signs and lab results help flag sepsis before it is clinically diagnosed?
- Decision owner: ICU/hospital staff, or attending physicians and nurses, who would act on an early-warning alert.
- Affected stakeholders: ICU patients and their families, bedside nurses and physicians, hospital administrators, and future researchers building on this benchmark.
- Time horizon: Patient-level, hour-by-hour observations over the course of a single ICU stay (data spans admission through discharge or the recorded outcome).
- Current non-authorized action: I am only exploring the historical, de-identified dataset for a class project; I am not building or deploying a clinical decision tool, and no patient care decisions will be made from this analysis.
- Focal system and environment: ICU patient monitoring and lab-ordering workflows at two U.S. hospital systems that contributed data to the 2019 PhysioNet/CinC Challenge.
- Essential entities, relationships, events, states, and processes: Patients (ICU_id), hourly time steps, vital-sign measurements (heart rate, respiration, temperature, blood pressure, O2 sat), lab values (drawn less frequently), static demographics (age, sex, ICU unit), and the SepsisLabel indicating onset relative to clinical criteria (Sepsis-3).
- Explicit exclusions: No clinical notes, imaging, medication/treatment records, outcome beyond sepsis labeling, or identifying information are included; only two contributing hospital systems are represented, so other care settings are out of scope.
- Original observation or record unit: One row = one hour of one ICU patient's stay (a single time step with whatever vitals/labs were recorded or missing that hour).
- Intended level of analysis: Patient-hour level for exploration, potentially aggregated to patient-level summaries (e.g., time-to-sepsis-onset) for the eventual project question.
- Target population or system: Adult ICU patients admitted to the two contributing hospital systems during the data collection period; not necessarily representative of ICU patients generally.
- Visible records: Per-hour vitals and labs (~40 variables), demographics, ICU length-of-stay counter, and a binary SepsisLabel column per patient-hour.
- Important missingness or selection mechanisms: Lab values are recorded only when clinically ordered, so missingness is informative (sicker patients get tested more often); only patients from two hospital systems are included, and only ICU admissions (not ED or general ward) are captured.
- Strongest currently supported claim: The data can support describing how vital-sign and lab patterns differ in the hours before a documented sepsis onset versus patients who never develop sepsis, within these two hospital systems.
- Important unsupported claim: The data cannot support claims that a model trained on it would generalize to other hospitals, patient populations, or care settings, nor can it establish causal treatment effects, since no intervention/treatment data are included.

## Boundary diagram

```mermaid
flowchart TB
    subgraph inside["Inside the domain boundary"]
        A["Patient-hour record\n(patient_id, hospital, icu_hour)"]
        B["Vitals: heart rate, O2 sat,\ntemperature, BP, respiration"]
        C["Labs: BUN, glucose, lactate,\nWBC, platelets, etc. (when ordered)"]
        D["Demographics: age, gender"]
        E["ICU context: icu_unit, hosp_admit_time"]
        F["SepsisLabel (per patient-hour)"]
        A --> B
        A --> C
        A --> D
        A --> E
        A --> F
    end

    subgraph outside["Outside the domain boundary"]
        G["Clinical notes / imaging"]
        H["Medications and treatments given"]
        I["Outcomes beyond sepsis flag\n(e.g., mortality, discharge disposition)"]
        J["Patient identity, exact dates,\nhospital name"]
        K["Other hospitals / care settings\n(ED, general ward, non-U.S., pediatric)"]
    end

    inside -.not observed.-> outside
```

Everything the model can use for this project lives inside the left box: a
row is one hour of one ICU patient's stay, described only by vitals, labs,
demographics, and a sepsis flag. Anything that would explain *why* a pattern
occurs (notes, treatments, identity, outcomes, other care settings) sits
outside the boundary and cannot be pulled in from this dataset.
