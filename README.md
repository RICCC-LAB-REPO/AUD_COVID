# Alcohol misuse and documented post-COVID condition after hospitalization for COVID-19

Analysis code for:

> Schwartz BA, Chaudhari V, Rojas JC, Keshavarzian A. Association of Pre-Hospitalization Alcohol Misuse with Post-Acute Sequelae of SARS-CoV-2 Infection: A Retrospective Cohort Study of Hospitalized Adults Using Natural Language Processing. *PLOS One* (under review).

This repository contains one [marimo](https://marimo.io) notebook that reproduces every statistic reported in the article from the de-identified analysis data set. Each step is explained in the notebook before the code that performs it, so the analysis can be audited top to bottom.

## Study summary

Retrospective cohort of adults hospitalized at Rush University Medical Center for COVID-19 between January 1, 2020, and May 31, 2024, drawn from the Rush CUREID cohort.

- **Exposure:** alcohol misuse identified by the SMART-AI classifier ([Afshar et al., *Lancet Digit Health* 2022](https://doi.org/10.1016/S2589-7500(22)00041-3); model: [Rush-SubstanceUse-AILab/SMART-AI](https://github.com/Rush-SubstanceUse-AILab/SMART-AI), commit `ae204a8`) applied to clinical notes from the 12 months before discharge from the index hospitalization. Patients with any classifier output of 0.05 or higher were classified as alcohol classifier positive.
- **Outcome:** documented post-COVID condition (PCC), defined as at least one of four PCC concepts (UMLS CUIs C5433293, C5828618, C5439539, C5784453) identified by Apache cTAKES in clinical notes within 12 months after discharge, excluding negated and uncertain mentions.
- **Analysis:** descriptive comparison of patient characteristics; unadjusted odds ratio and absolute difference; multivariable logistic regression adjusted for race, sex, diabetes mellitus, hypertension, chronic lung disease, chronic kidney disease, liver disease, depression or anxiety, and body mass index; and a sensitivity model adding cardiovascular disease, immunocompromised status, and active cancer.

The NLP steps (SMART-AI and cTAKES) were run on identified clinical notes inside the Rush health system and are not part of this repository. This notebook starts from their de-identified, patient-level outputs.

## Repository contents

| File | Purpose |
| --- | --- |
| `audcovid_analysis.py` | Marimo notebook: data checks, Table 1, Table 2 and unadjusted estimates, Table 3 and model diagnostics, sensitivity model |
| `README.md` | This file |
| `.gitignore` | Prevents data files, outputs, and caches from being committed |

## Notebook outline

| Section | Reproduces |
| --- | --- |
| 1. Load the de-identified workbook | Analytic cohort size |
| 2. Data checks | Completeness of exposure, outcome, and sex; valid race codes; missing-value counts |
| 3. Race categories | Race grouping used in Table 1 and in the model |
| 4. Table 1 | Patient characteristics and P values, including Black versus non-Black race |
| 5. Table 2 and unadjusted estimates | Documented PCC by group, unadjusted odds ratio, absolute difference |
| 6. Table 3 | Adjusted odds ratios, model sample, number of parameters, variance inflation factors |
| 7. Sensitivity model | Adjusted odds ratio for alcohol classifier status with three additional comorbidities |
| 8. Save the aggregate tables | Optional CSV export of the tables above |

## Data availability

The analysis data set is derived from the electronic health records of Rush University Medical Center and is not included in this repository. The de-identified workbook used by the notebook contains no names, record numbers, dates, or clinical notes; the underlying clinical data contain protected health information and cannot be shared publicly. Researchers who meet the criteria for access to confidential data may request access from the Rush University Medical Center Institutional Review Board; access requires institutional review board approval and a data use agreement.

The notebook expects an Excel workbook with two sheets, one row per patient in the same order:

| Sheet | Columns used |
| --- | --- |
| `De-ID Data` | `Alcohol`, `Postcovid` (0/1); `Race` (1 Black, 2 White, 3 other or unknown); `Sex` (1 male, 0 female); `DM`, `HTN`, `Lung`, `Kidney`, `Liver`, `Depression` (0/1); `BMI` |
| `Original Data` | `race_name`; `diabetes_mellitus`, `hypertension`, `cardiovascular_disease`, `chronic_lung_disease`, `chronic_kidney_disease`, `liver_disease`, `immunocompromised`, `cancer_active`, `depression_anxiety` (0/1) |

## Requirements

Python 3.11 or later. Dependencies are declared in the notebook header (PEP 723): marimo, numpy, openpyxl, pandas, scipy, and statsmodels. With [uv](https://docs.astral.sh/uv/), they are installed automatically.

## Running the notebook

```bash
# Read-only report in the browser
uvx marimo run --sandbox audcovid_analysis.py -- --workbook /path/to/workbook.xlsx

# Interactive editing
uvx marimo edit --sandbox audcovid_analysis.py -- --workbook /path/to/workbook.xlsx

# Headless run that saves the aggregate tables
uv run audcovid_analysis.py --workbook /path/to/workbook.xlsx --out results/
```

Without `--workbook`, the notebook shows a text box for the workbook path and stops until a path is given.

## Reporting conventions

Numbers are rounded once from full precision, half-up: odds ratios and 95% confidence intervals to 2 decimal places, P values to 3 decimal places (reported as <0.001 below that), and percentages to 1 decimal place. Percentages use patients with nonmissing data; race percentages exclude patients with unknown race. The multivariable models are complete-case analyses with Wald 95% confidence intervals.

## Privacy

The notebook displays and saves aggregate results only. Do not commit data files, notebook outputs, or the `__marimo__/` session folder; `.gitignore` excludes them.

## Citation

If you use this code, please cite the article above. A DOI will be added on publication.
