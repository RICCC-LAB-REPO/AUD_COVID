# Data availability

**No patient data are included in this repository, and none will be uploaded or deposited in any form.** This includes de-identified individual-level data.

## Why the data are restricted

The analysis variables were derived by natural language processing of clinical notes in the electronic health records of Rush University Medical Center. The source records contain protected health information, including the clinical notes, medical record numbers, ZIP codes, and dates of hospitalization and death. The study was conducted under a waiver of informed consent, and patients did not consent to public sharing of their records. Even without direct identifiers, the individual-level analysis data combine race, sex, body mass index, and multiple diagnoses from patients at a single hospital, a combination that could permit re-identification.

## How to request access

The de-identified individual-level analysis data are available on request from the Rush University Office of Legal Affairs (1700 West Van Buren Street, Suite 301, Chicago, IL 60612; telephone 312-942-6886) for researchers who meet the criteria for access to confidential data, subject to institutional review board approval and a data use agreement. The clinical notes cannot be shared.

## What is public

- The analysis code (`audcovid_analysis.py`), which reproduces every statistic in the article from the restricted workbook.
- The workbook structure and variable coding ([`data_dictionary.md`](data_dictionary.md)).
- A synthetic workbook generator (`synthetic/make_synthetic_workbook.py`) for checking that the code runs. Synthetic values are random and cannot reproduce or approximate any result.
- Aggregate results, reported in Tables 1 to 3 of the article.

## Safeguards in this repository

- `.gitignore` excludes spreadsheets, delimited text, statistical data formats, notebook session folders, and generated outputs.
- An automated test (`tests/test_notebook_synthetic.py`) fails if any data-like file is tracked by git.
- The notebook displays and saves aggregate results only.
