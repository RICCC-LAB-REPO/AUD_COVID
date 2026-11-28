# Study protocol and statistical methods

This document describes the study definitions reported by the research team and the statistical analysis implemented in `audcovid_analysis.py`. The notebook starts from supplied exposure, outcome, and covariate values. It does not reconstruct the cohort or independently validate the NLP extraction.

## 1. Objective

To determine whether alcohol misuse identified by a natural language processing (NLP) classifier was associated with documented post-COVID condition (PCC) within 12 months after discharge from the index hospitalization for COVID-19.

## 2. Design and setting

Retrospective cohort study at Rush University Medical Center, Chicago, Illinois. The study was approved by the Rush University Medical Center Institutional Review Board, which waived informed consent. Data were extracted on February 19, 2026.

## 3. Cohort

| Element | Definition |
| --- | --- |
| Source cohort | Rush CUREID cohort, maintained by the Rush Observational Medical Outcomes Partnership (OMOP) data team |
| Eligibility | Adults (18 years or older) admitted between January 1, 2020, and May 31, 2024, with a positive SARS-CoV-2 PCR test, meeting the Society of Critical Care Medicine Discovery VIRUS COVID-19 Registry adult-inpatient definition (admission for COVID-related illness rather than incidental positive testing) |
| Index hospitalization | First qualifying hospitalization |
| Survival to discharge | A known nonfatal final discharge disposition for the index hospitalization's contact serial number (CSN) was required, as confirmed by the research team. A standalone patient-level death date is not used to infer in-hospital death. The disposition is not supplied to this statistical notebook |
| Exclusions | No clinical documents before admission; no notes after discharge; insufficient demographic data; incomplete NLP processing; absence of a confirmed nonfatal final index-discharge disposition. Source-to-cohort counts are not available in this code |
| Follow-up-note requirement | At least one post-discharge clinical note was required. Whether the selection query required that note within the first 12 months remains to be verified; prediction/CUI flags are not note-availability flags |
| Ascertainment window | The PCC outcome uses the 12-month post-discharge concept flags. Every patient was discharged at least 12 months before extraction; this calendar window and one follow-up note do not establish continuous observation or complete follow-up |

## 4. Exposure: alcohol misuse (SMART-AI)

The Substance Misuse Algorithm for Referral to Treatment Using Artificial Intelligence (SMART-AI) is a deep learning classifier that estimates the probability of alcohol misuse from Unified Medical Language System (UMLS) concepts extracted from clinical notes by cTAKES. During model development, alcohol misuse was defined by Alcohol Use Disorders Identification Test (AUDIT) screening. It has been validated in hospitalized adults, including external validation against the AUDIT.

| Element | Definition |
| --- | --- |
| Reference model | Publicly released model, [Rush-SubstanceUse-AILab/SMART-AI](https://github.com/Rush-SubstanceUse-AILab/SMART-AI), commit `ae204a8`. This code does not verify the version actually executed upstream |
| Notes | All electronic health record clinical notes written during the 12 months before discharge from the index hospitalization, including notes from emergency department arrival through discharge |
| Patient-level rule | Alcohol classifier positive if **any** classifier output in the window had a predicted probability of 0.05 or higher; negative otherwise |
| Cutoff rationale | 0.05 is the default cutoff of the released model and was the optimal cutoff in its temporal validation |

The classifier output is a screening probability, not a diagnosis of alcohol use disorder. The window includes inpatient notes and therefore does not isolate pre-admission misuse. The analysis extract does not establish the scoring unit or the proportion classified from pre-admission versus inpatient notes.

## 5. Outcome: documented post-COVID condition

Clinical notes written during the 12 months after discharge were processed with Apache cTAKES (sentence segmentation, tokenization, part-of-speech tagging, named entity recognition, UMLS concept mapping, and negation and uncertainty assertion). Documented PCC was defined as at least one of the following UMLS concept unique identifiers (CUIs). Negated and uncertain mentions were not counted.

| CUI | Concept |
| --- | --- |
| C5433293 | Post-acute COVID-19 syndrome |
| C5828618 | Long COVID brain fog |
| C5439539 | Chronic post-COVID-19 syndrome |
| C5784453 | Postacute cardiovascular sequelae of SARS-CoV-2 infection, or long-term cardiovascular complications of COVID-19 |

The outcome reflects clinician documentation. It was not confirmed by structured clinical assessment or chart review; symptom onset, persistence, and alternative explanations were not assessed. Care received outside Rush was not captured, and post-discharge vital status was not reliably available. The cTAKES and UMLS versions used upstream are not verified by this code.

## 6. Covariates

Comorbidities are diagnoses recorded at discharge from the index hospitalization. Race and sex are from the electronic health record. Body mass index (BMI, kg/m²) is a continuous variable. Age was not available in the analysis data set. Variable names and coding are in [`data_dictionary.md`](data_dictionary.md).

## 7. Statistical analysis

| Analysis | Method |
| --- | --- |
| Patient characteristics (Table 1) | Pearson chi-square tests without continuity correction for categorical variables; Welch's t test for BMI. Percentages among patients with nonmissing data. Race grouped as Black, White, other, or unknown; race tests exclude unknown race. Black race also compared with all other known races |
| Outcome frequency (Table 2) | Documented PCC by alcohol classifier status |
| Unadjusted association | Odds ratio (OR) with Wald 95% confidence interval (CI) on the log scale; difference in proportions (percentage points) with Newcombe 95% CI |
| Adjusted association (Table 3) | Multivariable logistic regression (maximum likelihood) adjusted for race, sex, diabetes mellitus, hypertension, chronic lung disease, chronic kidney disease, liver disease, depression or anxiety, and BMI. Race modeled as 3 categories with Black as reference (White; other or unknown). 12 parameters including the intercept |
| Missing data | Complete-case analysis after unknown race is coded as other or unknown; missing values are counted by variable, not imputed |
| Diagnostics | Maximum-likelihood convergence is checked; variance inflation factors for non-intercept model terms |
| Sensitivity analysis | Primary model refit with cardiovascular disease, immunocompromised status, and active cancer added |
| Inference | Wald 95% CIs for adjusted ORs; two-sided P<0.05. Associations of covariates other than alcohol are exploratory and not adjusted for multiple comparisons |

## 8. Reporting conventions

Values are rounded once from full precision, half-up: ORs and CIs to 2 decimal places, P values to 3 decimal places (<0.001 below that), percentages and BMI summaries to 1 decimal place. For depression or anxiety, whose rounded lower confidence limit (1.00) and P value (0.050) lie at the conventional boundary, the unrounded values are also reported.

## 9. Software

The article's results were produced with Python 3.14.6, pandas 3.1.1, NumPy 2.5.5, SciPy 1.18.1, statsmodels 0.15.0, openpyxl 3.1.5, and marimo 0.26.0 (pinned in `requirements.txt`). The NLP steps (SMART-AI and cTAKES) were run inside the Rush health system on identified clinical notes and are not part of this repository.
