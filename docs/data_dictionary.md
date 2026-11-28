# Data dictionary

Structure of the restricted analysis workbook read by `audcovid_analysis.py`. This file lists variable names and coding only; it contains no data. The synthetic workbook produced by `synthetic/make_synthetic_workbook.py` has the same structure.

The workbook has two sheets with one row per patient, in the same row order. It contains no names, medical record numbers, dates, ZIP codes, or clinical notes.

## Sheet `De-ID Data` (analysis variables)

| Variable | Type | Coding | Definition | Used in |
| --- | --- | --- | --- | --- |
| `Alcohol` | Binary | 1 positive, 0 negative | Alcohol classifier status: any SMART-AI output ≥0.05 in notes from the 12 months before discharge from the index hospitalization | Exposure; all tables |
| `Postcovid` | Binary | 1 yes, 0 no | Documented post-COVID condition: at least one of four PCC CUIs (affirmed, not uncertain) in notes within 12 months after discharge | Outcome; Tables 2 and 3 |
| `Race` | Categorical | 1 Black, 2 White, 3 other or unknown | Race for the regression model (Black is the reference) | Table 3 |
| `Sex` | Binary | 1 male, 0 female | Sex recorded in the electronic health record | Tables 1 and 3 |
| `DM` | Binary | 1 yes, 0 no; blank missing | Diabetes mellitus | Table 3 |
| `HTN` | Binary | 1 yes, 0 no; blank missing | Hypertension | Table 3 |
| `Lung` | Binary | 1 yes, 0 no; blank missing | Chronic lung disease | Table 3 |
| `Kidney` | Binary | 1 yes, 0 no; blank missing | Chronic kidney disease | Table 3 |
| `Liver` | Binary | 1 yes, 0 no; blank missing | Liver disease | Table 3 |
| `Depression` | Binary | 1 yes, 0 no; blank missing | Depression or anxiety | Table 3 |
| `BMI` | Continuous | kg/m²; blank missing | Body mass index | Tables 1 and 3 |

## Sheet `Original Data` (source fields)

| Variable | Type | Coding | Definition | Used in |
| --- | --- | --- | --- | --- |
| `race_name` | Text | e.g., "Black or African American", "White", "Asian", "Unknown", "Refusal" | Detailed race. Grouped as Black, White, other (American Indian or Alaska Native, Asian, Native Hawaiian or Other Pacific Islander, other race), or unknown (unknown, refusal, did not encounter, unspecified, blank) | Table 1 |
| `diabetes_mellitus` | Binary | 1/0; blank missing | Diabetes mellitus | Table 1 |
| `hypertension` | Binary | 1/0; blank missing | Hypertension | Table 1 |
| `cardiovascular_disease` | Binary | 1/0; blank missing | Cardiovascular disease | Table 1; sensitivity model |
| `chronic_lung_disease` | Binary | 1/0; blank missing | Chronic lung disease | Table 1 |
| `chronic_kidney_disease` | Binary | 1/0; blank missing | Chronic kidney disease | Table 1 |
| `liver_disease` | Binary | 1/0; blank missing | Liver disease | Table 1 |
| `immunocompromised` | Binary | 1/0; blank missing | Immunocompromised status | Table 1; sensitivity model |
| `cancer_active` | Binary | 1/0; blank missing | Active cancer | Table 1; sensitivity model |
| `depression_anxiety` | Binary | 1/0; blank missing | Depression or anxiety | Table 1 |

Comorbidities are diagnoses recorded at discharge from the index hospitalization.
