# Alcohol misuse and documented post-COVID condition after hospitalization for COVID-19

[![tests](https://github.com/RICCC-LAB-REPO/AUD_COVID/actions/workflows/tests.yml/badge.svg)](https://github.com/RICCC-LAB-REPO/AUD_COVID/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Analysis code for:

> Schwartz BA, Chaudhari V, Rojas JC, Keshavarzian A. Association of pre-hospitalization alcohol misuse with post-acute sequelae of SARS-CoV-2 infection: A retrospective cohort study of hospitalized adults using natural language processing. *PLOS One* (under review).

This repository contains the complete statistical analysis for the article: a single [marimo](https://marimo.io) notebook that reproduces every statistic reported in the article from the restricted analysis data set. Each step is explained in the notebook before the code that performs it. **No patient data are included** (see [Data availability](#data-availability)).

## Contents

- [Study at a glance](#study-at-a-glance)
- [Analysis pipeline](#analysis-pipeline)
- [Repository structure](#repository-structure)
- [Quick start with synthetic data](#quick-start-with-synthetic-data)
- [Reproducing the article](#reproducing-the-article)
- [Outputs and their place in the article](#outputs-and-their-place-in-the-article)
- [Statistical methods](#statistical-methods)
- [Data availability](#data-availability)
- [Software environment](#software-environment)
- [Citation](#citation)
- [License and contact](#license-and-contact)

## Study at a glance

| Element | Description |
| --- | --- |
| Question | Is alcohol misuse identified by an NLP classifier associated with documented post-COVID condition (PCC) within 12 months after hospitalization for COVID-19? |
| Design | Retrospective cohort, single academic medical center (Rush University Medical Center, Chicago) |
| Population | Adults hospitalized for COVID-19 (SARS-CoV-2 PCR positive), January 1, 2020, to May 31, 2024; first hospitalization; survivors of the index hospitalization; Rush CUREID cohort |
| Exposure | Alcohol classifier positive: any [SMART-AI](https://github.com/Rush-SubstanceUse-AILab/SMART-AI) (commit `ae204a8`) output ≥0.05 in clinical notes from the 12 months before discharge from the index hospitalization |
| Outcome | Documented PCC: at least one of four PCC concepts (UMLS CUIs C5433293, C5828618, C5439539, C5784453) identified by Apache cTAKES in clinical notes within 12 months after discharge, excluding negated and uncertain mentions |
| Primary analysis | Multivariable logistic regression adjusted for race, sex, diabetes mellitus, hypertension, chronic lung disease, chronic kidney disease, liver disease, depression or anxiety, and body mass index |
| Secondary analyses | Unadjusted odds ratio and absolute risk difference; sensitivity model adding cardiovascular disease, immunocompromised status, and active cancer |

Full definitions: [`docs/study_protocol.md`](docs/study_protocol.md).

## Analysis pipeline

```mermaid
flowchart LR
    A["Rush EHR<br/>clinical notes<br/>(identified)"] --> B["SMART-AI classifier<br/>notes 12 months<br/>before discharge"]
    A --> C["Apache cTAKES<br/>notes 12 months<br/>after discharge"]
    B --> D["Restricted<br/>de-identified<br/>analysis workbook"]
    C --> D
    D --> E["audcovid_analysis.py<br/>(this repository)"]
    E --> F["Tables 1-3,<br/>unadjusted and<br/>sensitivity estimates"]
    classDef restricted fill:#f4e1e1,stroke:#a33;
    classDef public fill:#e1f0e1,stroke:#3a3;
    class A,B,C,D restricted;
    class E,F public;
```

Steps in red run inside the Rush health system on protected health information and are not part of this repository. Steps in green are public.

## Repository structure

```
AUD_COVID/
├── audcovid_analysis.py              Analysis notebook (marimo); reproduces every reported statistic
├── docs/
│   ├── study_protocol.md             Design, cohort, exposure, outcome, covariates, statistical methods
│   ├── data_dictionary.md            Workbook structure and variable coding (no data)
│   └── data_availability.md          Why data are restricted and how to request access
├── synthetic/
│   └── make_synthetic_workbook.py    Generates a random workbook with the same structure (testing only)
├── tests/
│   └── test_notebook_synthetic.py    End-to-end test on synthetic data; guard against tracked data files
├── .github/workflows/tests.yml       Runs the tests on every push
├── requirements.txt                  Exact package versions used for the article
├── CITATION.cff                      Citation metadata
├── LICENSE                           MIT License
└── .gitignore                        Excludes data files and outputs
```

## Quick start with synthetic data

The synthetic workbook has the same structure as the restricted data, but every value is random. It shows that the code runs; it cannot reproduce or approximate any result in the article.

```bash
git clone https://github.com/RICCC-LAB-REPO/AUD_COVID.git
cd AUD_COVID
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python synthetic/make_synthetic_workbook.py --out workbook_SYNTHETIC.xlsx
python audcovid_analysis.py --workbook workbook_SYNTHETIC.xlsx --out results_SYNTHETIC/
python -m pytest tests/
```

## Reproducing the article

With approved access to the restricted workbook ([Data availability](#data-availability)):

```bash
# Read-only report in the browser
marimo run audcovid_analysis.py -- --workbook /path/to/workbook.xlsx

# Interactive, step-by-step review
marimo edit audcovid_analysis.py -- --workbook /path/to/workbook.xlsx

# Headless run that saves the aggregate tables as CSV files
python audcovid_analysis.py --workbook /path/to/workbook.xlsx --out results/
```

With [uv](https://docs.astral.sh/uv/), `uvx marimo run --sandbox audcovid_analysis.py -- --workbook PATH` installs the dependencies declared in the notebook header (PEP 723) automatically. Without `--workbook`, the notebook shows a text box for the path and waits.

## Outputs and their place in the article

| Notebook section | Output file (`--out`) | Article |
| --- | --- | --- |
| 1. Load the workbook | — | Analytic cohort size |
| 2. Data checks | — | Completeness and coding checks; missing-value counts (Results) |
| 3. Race categories | — | Race grouping (Table 1 and model) |
| 4. Table 1 | `table1.csv`, `black_vs_nonblack_p.txt` | Table 1; Black versus non-Black comparison (Abstract, Results) |
| 5. Table 2 and unadjusted estimates | `table2.csv`, `unadjusted_estimates.csv` | Table 2; unadjusted OR and absolute difference (Abstract, Results) |
| 6. Table 3 and diagnostics | `table3.csv`, `model_summary.csv` | Table 3; model sample, parameters, variance inflation factors, unrounded boundary values |
| 7. Sensitivity model | `sensitivity_model.csv` | Sensitivity analysis (Results) |
| 8. Save | — | Writes the files above (aggregate only) |

## Statistical methods

- **Table 1:** Pearson chi-square tests (no continuity correction) for categorical variables; Welch's t test for BMI; percentages among patients with nonmissing data; race tests exclude unknown race; Black versus all other known races tested separately.
- **Unadjusted association:** odds ratio with Wald 95% CI; difference in proportions with Newcombe 95% CI.
- **Adjusted association:** maximum-likelihood logistic regression with Wald 95% CIs; race as 3 categories (Black reference; White; other or unknown); 12 parameters including the intercept; complete-case analysis; collinearity assessed by variance inflation factors.
- **Sensitivity analysis:** primary model plus cardiovascular disease, immunocompromised status, and active cancer.
- **Inference:** two-sided P<0.05; associations of covariates other than alcohol are exploratory and not adjusted for multiple comparisons.
- **Rounding:** once from full precision, half-up; ORs and CIs to 2 decimals, P values to 3 decimals (<0.001 below), percentages to 1 decimal.

## Data availability

**No patient data are included in this repository, and none will be uploaded or deposited in any form**, including de-identified individual-level data. The analysis variables were derived from clinical notes in the electronic health records of Rush University Medical Center, and the source records contain protected health information. Patients did not consent to public sharing of their records.

The de-identified individual-level analysis data are available on request from the Rush University Office of Legal Affairs (1700 West Van Buren Street, Suite 301, Chicago, IL 60612; telephone 312-942-6886) for researchers who meet the criteria for access to confidential data, subject to institutional review board approval and a data use agreement. The clinical notes cannot be shared. Details: [`docs/data_availability.md`](docs/data_availability.md).

Privacy safeguards: `.gitignore` excludes data files and outputs; the test suite fails if any data-like file is tracked; the notebook displays and saves aggregate results only. Do not commit data, outputs, or the `__marimo__/` session folder.

## Software environment

Results in the article were produced with Python 3.14.6 and the exact package versions in [`requirements.txt`](requirements.txt): marimo 0.26.0, NumPy 2.5.5, openpyxl 3.1.5, pandas 3.1.1, SciPy 1.18.1, and statsmodels 0.15.0. The NLP steps used the SMART-AI model at commit [`ae204a8`](https://github.com/Rush-SubstanceUse-AILab/SMART-AI) and Apache cTAKES.

## Citation

If you use this code, please cite the article (DOI to be added on publication). Citation metadata are in [`CITATION.cff`](CITATION.cff).

## License and contact

Code is released under the [MIT License](LICENSE). Questions about the study: Benjamin A. Schwartz, Rush University (Benjamin_a_schwartz@rush.edu).
