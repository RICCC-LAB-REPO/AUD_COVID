# /// script
# requires-python = ">=3.14,<3.15"
# dependencies = [
#     "marimo==0.26.0",
#     "numpy==2.5.5",
#     "openpyxl==3.1.5",
#     "pandas==3.1.1",
#     "scipy==1.18.1",
#     "statsmodels==0.15.0",
# ]
# ///

import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def introduction(mo):
    mo.md(r"""
    # Alcohol misuse and post-COVID syndrome: analysis notebook

    This notebook computes the descriptive, unadjusted, adjusted, and sensitivity estimates, and the
    full regression results in S1 Appendix, for
    *Association of alcohol misuse with post-acute sequelae of SARS-CoV-2 infection: A retrospective
    cohort study of hospitalized adults using natural language processing* (submitted to PLOS One).
    It starts from supplied analysis variables; it does not reproduce cohort construction or NLP extraction.

    **Data.** The input is the de-identified analysis workbook. It contains no names,
    record numbers, dates, or clinical notes, and it is **not** distributed with this code
    because it is derived from patient health records. Access requests go to the Rush
    University Office of Legal Affairs, subject to Rush authorization (see `docs/data_availability.md`).
    The authors cannot guarantee access. To check that the code runs, use the synthetic workbook
    from `synthetic/make_synthetic_workbook.py`.

    **How to run.**

    - Read-only report: `uv run marimo run audcovid_analysis.py -- --workbook PATH`
    - Interactive: `uv run marimo edit audcovid_analysis.py -- --workbook PATH`
    - Save the aggregate tables: add `--out FOLDER`
    - Draw Fig 1 from the saved Table 2: `python make_figure1.py --results FOLDER`

    The notebook displays and saves aggregate results only.
    """)
    return


@app.cell
def imports():
    from decimal import Decimal, ROUND_HALF_UP
    from pathlib import Path

    import numpy as np
    import pandas as pd
    import statsmodels.api as sm
    from scipy.stats import chi2_contingency, ttest_ind
    from statsmodels.stats.contingency_tables import Table2x2
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    from statsmodels.stats.proportion import confint_proportions_2indep

    return (
        Decimal,
        Path,
        ROUND_HALF_UP,
        Table2x2,
        chi2_contingency,
        confint_proportions_2indep,
        np,
        pd,
        sm,
        ttest_ind,
        variance_inflation_factor,
    )


@app.cell
def rounding_rules(mo):
    mo.md(r"""
    ## Reporting rules

    Numbers are rounded once, from full precision, using round-half-up: odds ratios (ORs)
    and confidence intervals (CIs) to 2 decimals, P values to 3 decimals (shown as
    `<0.001` below that), and percentages to 1 decimal. These helpers apply the rules.
    """)
    return


@app.cell
def formatting(Decimal, ROUND_HALF_UP):
    def rnd(x, digits):
        text = format(Decimal(str(float(x))).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP), "f")
        if text.startswith("-") and float(text) == 0:
            return text[1:]
        return text.replace("-", "\u2212")

    def ptxt(p):
        return "<0.001" if p < 0.001 else rnd(p, 3)

    def n_pct(k, n):
        return f"{k:,} ({rnd(100 * k / n, 1)})"

    return n_pct, ptxt, rnd


@app.cell
def load_explained(mo):
    mo.md(r"""
    ## 1. Load the de-identified workbook

    The workbook has two sheets with one row per patient, in the same order:

    - **De-ID Data**: the analysis variables. `Alcohol` is the SMART-AI classifier flag
      (1 = any classifier output ≥0.05 in notes from the 12 months before discharge from
      the index hospitalization). `Postcovid` is the outcome flag (1 = at least one of four
      post-COVID condition concepts in notes within 12 months after discharge). `Race` is
      coded 1 Black, 2 White, 3 other or unknown. `Sex` is 1 for male.
    - **Original Data**: the source fields used for detailed race categories and for the
      comorbidities that are not in the first sheet.

    The path comes from `--workbook`, or from the text box when no argument is given.
    """)
    return


@app.cell
def workbook_input(mo):
    workbook_box = mo.ui.text(value=mo.cli_args().get("workbook", ""), label="Workbook path", full_width=True)
    workbook_box
    return (workbook_box,)


@app.cell
def load_data(Path, mo, pd, workbook_box):
    mo.stop(not workbook_box.value,
            mo.md("**Enter the path to the de-identified workbook to run the analysis.**"))
    workbook = Path(workbook_box.value).expanduser()
    if not workbook.is_file():
        raise FileNotFoundError("Workbook not found; no new analysis was produced.")
    prepared = pd.read_excel(workbook, sheet_name="De-ID Data")
    source = pd.read_excel(workbook, sheet_name="Original Data", dtype={"race_name": "string"})
    _mapping = {"DM": "diabetes_mellitus", "HTN": "hypertension", "Lung": "chronic_lung_disease",
                "Kidney": "chronic_kidney_disease", "Liver": "liver_disease", "Depression": "depression_anxiety"}
    _source_binary = list(_mapping.values()) + ["cardiovascular_disease", "immunocompromised", "cancer_active"]
    _required = {"Alcohol", "Postcovid", "Race", "Sex", "BMI", *_mapping}
    if not _required <= set(prepared) or not {"race_name", *_source_binary} <= set(source):
        raise ValueError("Workbook is missing required analysis columns.")
    if len(prepared) != len(source) or prepared.empty:
        raise ValueError("Workbook sheets must have the same nonzero row count.")
    for _column in ["Alcohol", "Postcovid", "Sex"]:
        if not prepared[_column].isin([0, 1]).all():
            raise ValueError(f"{_column} must be complete and coded 0/1.")
    if not prepared["Race"].isin([1, 2, 3]).all():
        raise ValueError("Race must be complete and coded 1/2/3.")
    for _frame, _columns in [(prepared, list(_mapping)), (source, _source_binary)]:
        for _column in _columns:
            if not _frame[_column].dropna().isin([0, 1]).all():
                raise ValueError(f"{_column} must be coded 0/1 or missing.")
    if not pd.api.types.is_numeric_dtype(prepared["BMI"]) or prepared["BMI"].isin([float("inf"), -float("inf")]).any():
        raise ValueError("BMI must be numeric and finite when present.")
    for _analysis, _original in _mapping.items():
        _matches = prepared[_analysis].eq(source[_original]) | (prepared[_analysis].isna() & source[_original].isna())
        if not _matches.all():
            raise ValueError("Duplicated fields disagree; verify workbook sheet alignment.")
    _race_names = source["race_name"].fillna("").str.strip()
    _expected_race = _race_names.map({"Black or African American": 1, "White": 2}).fillna(3)
    if not prepared["Race"].eq(_expected_race).all():
        raise ValueError("Source race groups disagree with analysis race codes.")
    mo.md(f"Loaded and validated **{len(prepared):,}** patients from both sheets.")
    return prepared, source


@app.cell
def checks_explained(mo):
    mo.md(r"""
    ## 2. Data checks

    Before any statistic is computed, the notebook confirms that both sheets have the same
    number of rows, that the exposure, outcome, and sex flags are complete 0/1 variables,
    and that race uses only the codes 1, 2, and 3. The table below should show every check
    as passed. Missing values are counted, not filled in.
    """)
    return


@app.cell
def data_checks(mo, pd, prepared, source):
    checks = pd.DataFrame([
        ("Sheets have the same number of rows", len(prepared) == len(source)),
        ("Alcohol flag is complete and 0/1", prepared["Alcohol"].isin([0, 1]).all()),
        ("Outcome flag is complete and 0/1", prepared["Postcovid"].isin([0, 1]).all()),
        ("Sex is complete and 0/1", prepared["Sex"].isin([0, 1]).all()),
        ("Race codes are 1, 2, or 3", prepared["Race"].isin([1, 2, 3]).all()),
    ], columns=["Check", "Passed"])
    if not checks["Passed"].all():
        raise ValueError("A data check failed; see the table above.")
    missing = pd.DataFrame({
        "Variable": list(prepared.columns) + list(source.columns),
        "Patients with missing value": [int(prepared[c].isna().sum()) for c in prepared] +
                                      [int(source[c].isna().sum()) for c in source],
    })
    mo.vstack([mo.ui.table(checks, selection=None), mo.ui.table(missing, selection=None)])
    return


@app.cell
def race_explained(mo):
    mo.md(r"""
    ## 3. Race categories

    For Table 1, race is grouped as Black, White, other (American Indian or Alaska Native,
    Asian, Native Hawaiian or Other Pacific Islander, and other race), and unknown
    (unknown, refused, not recorded). Percentages for race use patients with known race.
    In the regression model, race uses the three codes in the first sheet, with Black as
    the reference category.
    """)
    return


@app.cell
def race_groups(pd, source):
    unknown_labels = {"unknown", "refusal", "did not encounter", "unspecified", "*unspecified", ""}
    race_name = source["race_name"].fillna("").str.strip()
    race = pd.Series("Other", index=race_name.index)
    race[race_name == "Black or African American"] = "Black"
    race[race_name == "White"] = "White"
    race[race_name.str.lower().isin(unknown_labels)] = "Unknown"
    known_race = race != "Unknown"
    return known_race, race


@app.cell
def table1_explained(mo):
    mo.md(r"""
    ## 4. Table 1: patient characteristics

    Characteristics are compared between alcohol classifier–positive and –negative
    patients. Categorical variables use Pearson chi-square tests (no continuity
    correction) among patients with nonmissing data; BMI uses Welch's t test. The race
    P value compares Black, White, and other race among patients with known race. A
    separate test compares Black with all other known races, as reported in the Abstract.
    """)
    return


@app.cell
def table1(chi2_contingency, known_race, mo, n_pct, pd, prepared, ptxt, race, rnd, source, ttest_ind):
    positive, negative = prepared["Alcohol"] == 1, prepared["Alcohol"] == 0
    comorbidities = [("Diabetes mellitus", "diabetes_mellitus"), ("Hypertension", "hypertension"),
                     ("Cardiovascular disease", "cardiovascular_disease"), ("Chronic lung disease", "chronic_lung_disease"),
                     ("Chronic kidney disease", "chronic_kidney_disease"), ("Liver disease", "liver_disease"),
                     ("Immunocompromised status", "immunocompromised"), ("Active cancer", "cancer_active"),
                     ("Depression or anxiety", "depression_anxiety")]

    def binary_row(label, values):
        known = [values[g].dropna() for g in (positive, negative)]
        counts = [[int((k == 1).sum()), int((k == 0).sum())] for k in known]
        return [label, *[n_pct(c[0], sum(c)) for c in counts], ptxt(chi2_contingency(counts, correction=False).pvalue)]

    race_p = chi2_contingency(pd.crosstab(race[known_race], prepared["Alcohol"][known_race]).to_numpy(), correction=False).pvalue
    black_p = chi2_contingency(pd.crosstab(race[known_race] == "Black", prepared["Alcohol"][known_race]).to_numpy(), correction=False).pvalue
    bmi = [prepared["BMI"][g].dropna() for g in (positive, negative)]
    rows = [binary_row("Male sex, n (%)", prepared["Sex"]), ["Race, n (%)", "", "", ptxt(race_p)]]
    rows += [[r, *[n_pct(int((race[g & known_race] == r).sum()), int((g & known_race).sum())) for g in (positive, negative)], ""]
             for r in ("Black", "White", "Other")]
    rows.append(["Unknown, n", *[f"{int((race[g] == 'Unknown').sum()):,}" for g in (positive, negative)], ""])
    rows.append(["BMI, mean (SD), kg/m²", *[f"{rnd(b.mean(), 1)} ({rnd(b.std(ddof=1), 1)})" for b in bmi],
                 ptxt(ttest_ind(bmi[0], bmi[1], equal_var=False).pvalue)])
    rows.append(["Comorbidities, n (%)", "", "", ""])
    rows += [binary_row(label, source[col]) for label, col in comorbidities]
    table_1 = pd.DataFrame(rows, columns=["Characteristic", f"Alcohol classifier positive (n={int(positive.sum()):,})",
                                          f"Alcohol classifier negative (n={int(negative.sum()):,})", "P value"])
    mo.vstack([mo.ui.table(table_1, selection=None),
               mo.md(f"Black versus all other known races: **P = {ptxt(black_p)}**.")])
    return black_p, negative, positive, table_1


@app.cell
def table2_explained(mo):
    mo.md(r"""
    ## 5. Table 2 and unadjusted estimates

    Table 2 counts patients with and without documented post-COVID condition (PCC) in each
    group. The unadjusted odds ratio uses a normal-approximation (Wald) interval on the log
    scale. The absolute difference is the percentage-point difference in documented PCC,
    positive minus negative, with a Newcombe 95% CI.
    """)
    return


@app.cell
def table2(Table2x2, confint_proportions_2indep, mo, n_pct, negative, np, pd, positive, prepared, ptxt, rnd):
    outcome = prepared["Postcovid"]
    k1, n1 = int(outcome[positive].sum()), int(positive.sum())
    k0, n0 = int(outcome[negative].sum()), int(negative.sum())
    table_2 = pd.DataFrame([["Documented PCC, n (%)", n_pct(k1, n1), n_pct(k0, n0)],
                            ["No documented PCC, n (%)", n_pct(n1 - k1, n1), n_pct(n0 - k0, n0)]],
                           columns=["Outcome", "Alcohol classifier positive", "Alcohol classifier negative"])
    two_by_two = Table2x2(np.array([[k1, n1 - k1], [k0, n0 - k0]]), shift_zeros=False)
    or_low, or_high = two_by_two.oddsratio_confint(alpha=0.05, method="normal")
    diff_low, diff_high = confint_proportions_2indep(k1, n1, k0, n0, method="newcomb", compare="diff", alpha=0.05)
    unadjusted = pd.DataFrame([
        ["Unadjusted OR", rnd(two_by_two.oddsratio, 2), rnd(or_low, 2), rnd(or_high, 2), ptxt(two_by_two.oddsratio_pvalue())],
        ["Absolute difference, percentage points", rnd(100 * (k1 / n1 - k0 / n0), 2), rnd(100 * diff_low, 2), rnd(100 * diff_high, 2), ""],
    ], columns=["Estimate", "Value", "Lower 95% CI", "Upper 95% CI", "P value"])
    mo.vstack([mo.ui.table(table_2, selection=None), mo.ui.table(unadjusted, selection=None)])
    return table_2, unadjusted


@app.cell
def model_explained(mo):
    mo.md(r"""
    ## 6. Table 3: multivariable logistic regression

    The adjusted model includes alcohol classifier status, race (3 categories, Black as
    reference), sex, diabetes mellitus, hypertension, chronic lung disease, chronic kidney
    disease, liver disease, depression or anxiety, and BMI. Patients with any missing
    covariate are excluded (complete-case analysis). The model is fit by maximum
    likelihood; CIs are Wald intervals. Associations of covariates other than alcohol are
    exploratory and not adjusted for multiple comparisons.

    The same function is reused in Section 7 for the sensitivity model.
    """)
    return


@app.cell
def model_function(np, sm, variance_inflation_factor):
    base_covariates = ["Alcohol", "Sex", "DM", "HTN", "Lung", "Kidney", "Liver", "Depression", "BMI"]

    def fit_model(prepared, source, extra=None):
        extra = extra or {}
        data = prepared[["Postcovid", "Race"] + base_covariates].copy()
        for name, column in extra.items():
            data[name] = source[column].to_numpy()
        data = data.dropna()
        x = data[base_covariates + list(extra)].copy()
        x["Race_White"] = (data["Race"] == 2).astype(float)
        x["Race_Other"] = (data["Race"] == 3).astype(float)
        x = sm.add_constant(x, has_constant="add")
        result = sm.Logit(data["Postcovid"], x).fit(method="newton", maxiter=300, tol=1e-10, disp=False)
        if not result.mle_retvals["converged"]:
            raise RuntimeError("Model did not converge")
        vif = [variance_inflation_factor(x.to_numpy(), i) for i in range(1, x.shape[1])]
        return {"result": result, "ci": np.exp(result.conf_int()), "n": len(data),
                "events": int(data["Postcovid"].sum()), "parameters": x.shape[1], "vif": vif}

    return (fit_model,)


@app.cell
def table3(fit_model, mo, np, pd, prepared, ptxt, rnd, source):
    primary = fit_model(prepared, source)
    labels = [("Alcohol", "Alcohol classifier positive (vs negative)"), ("Race_White", "Race: White (vs Black)"),
              ("Race_Other", "Race: Other or unknown (vs Black)"), ("Sex", "Male sex (vs female)"),
              ("DM", "Diabetes mellitus"), ("HTN", "Hypertension"), ("Lung", "Chronic lung disease"),
              ("Kidney", "Chronic kidney disease"), ("Liver", "Liver disease"),
              ("Depression", "Depression or anxiety"), ("BMI", "BMI, per 1 kg/m²")]
    primary_fit, primary_ci = primary["result"], primary["ci"]
    table_3 = pd.DataFrame([[label, f"{rnd(np.exp(primary_fit.params[k]), 2)} ({rnd(primary_ci.loc[k, 0], 2)}–{rnd(primary_ci.loc[k, 1], 2)})",
                             ptxt(primary_fit.pvalues[k])] for k, label in labels],
                           columns=["Variable", "Adjusted OR (95% CI)", "P value"])
    mo.ui.table(table_3, selection=None)
    return primary, table_3


@app.cell
def diagnostics_explained(mo):
    mo.md(r"""
    ### Model sample and diagnostics

    These are the model size, number of patients with documented PCC, number of estimated
    parameters, and the range of variance inflation factors (collinearity). The unrounded
    values for depression or anxiety are shown because its rounded lower confidence limit
    (1.00) and P value (0.050) sit at the conventional boundary.
    """)
    return


@app.cell
def diagnostics(mo, pd, prepared, primary, rnd):
    model_summary = pd.DataFrame([
        ("Patients in the analysis file", f"{len(prepared):,}"),
        ("Patients in the model (complete covariate data)", f"{primary['n']:,}"),
        ("Patients excluded for missing covariates", f"{len(prepared) - primary['n']:,}"),
        ("Patients in the model with documented PCC", f"{primary['events']:,}"),
        ("Parameters including the intercept", str(primary["parameters"])),
        ("Variance inflation factor range", f"{rnd(min(primary['vif']), 2)}–{rnd(max(primary['vif']), 2)}"),
        ("Depression or anxiety: unrounded lower 95% confidence limit", rnd(primary["ci"].loc["Depression", 0], 3)),
        ("Depression or anxiety: unrounded P value", rnd(primary["result"].pvalues["Depression"], 4)),
    ], columns=["Measure", "Value"])
    mo.ui.table(model_summary, selection=None)
    return (model_summary,)


@app.cell
def sensitivity_explained(mo):
    mo.md(r"""
    ## 7. Sensitivity model with three additional comorbidities

    The primary model is refit with cardiovascular disease, immunocompromised status, and
    active cancer added. These are diagnoses recorded at discharge from the index
    hospitalization. Only the alcohol classifier estimate is reported in the manuscript;
    the three added terms are shown here for completeness.
    """)
    return


@app.cell
def sensitivity(fit_model, mo, np, pd, prepared, ptxt, rnd, source):
    extended = fit_model(prepared, source, {"Cardiovascular disease": "cardiovascular_disease",
                                            "Immunocompromised status": "immunocompromised",
                                            "Active cancer": "cancer_active"})
    extended_fit, extended_ci = extended["result"], extended["ci"]
    terms = ["Alcohol", "Cardiovascular disease", "Immunocompromised status", "Active cancer"]
    sensitivity_table = pd.DataFrame([[("Alcohol classifier positive" if k == "Alcohol" else k),
                                       f"{rnd(np.exp(extended_fit.params[k]), 2)} ({rnd(extended_ci.loc[k, 0], 2)}–{rnd(extended_ci.loc[k, 1], 2)})",
                                       ptxt(extended_fit.pvalues[k])] for k in terms],
                                     columns=["Variable", "Adjusted OR (95% CI)", "P value"])
    mo.vstack([mo.md(f"Model patients: **{extended['n']:,}**; with documented PCC: **{extended['events']:,}**; "
                     f"parameters: **{extended['parameters']}**."),
               mo.ui.table(sensitivity_table, selection=None)])
    return extended, sensitivity_table


@app.cell
def full_regression_explained(mo):
    mo.md(r"""
    ## 8. Full regression results (S1 Appendix)

    S1 Appendix reports every term of three logistic regression models: the unadjusted
    model (alcohol classifier status only), the primary adjusted model (Section 6), and the
    sensitivity model (Section 7). No model is respecified here; the adjusted fits are the
    ones already shown. Coefficients are on the log-odds scale with model-based standard
    errors, Wald 95% CIs, and two-sided Wald P values. The intercept has no odds ratio.
    The unadjusted logistic model gives the same odds ratio as the 2×2 table in Section 5.
    Fit statistics for each model follow the term tables.
    """)
    return


@app.cell
def full_regression(extended, mo, np, pd, prepared, primary, ptxt, rnd, sm):
    _crude_data = prepared[["Postcovid", "Alcohol"]].dropna()
    _crude_x = sm.add_constant(_crude_data[["Alcohol"]].astype(float), has_constant="add")
    _crude_fit = sm.Logit(_crude_data["Postcovid"], _crude_x).fit(method="newton", maxiter=300, tol=1e-10, disp=False)
    if not _crude_fit.mle_retvals["converged"]:
        raise RuntimeError("Model did not converge")
    _crude = {"result": _crude_fit, "n": len(_crude_data), "events": int(_crude_data["Postcovid"].sum()),
              "parameters": _crude_x.shape[1]}
    _term_labels = {"const": "Intercept", "Alcohol": "Alcohol classifier positive vs negative",
                    "Sex": "Male vs female sex", "DM": "Diabetes mellitus", "HTN": "Hypertension",
                    "Lung": "Chronic lung disease", "Kidney": "Chronic kidney disease", "Liver": "Liver disease",
                    "Depression": "Depression or anxiety", "BMI": "Body mass index, per kg/m²",
                    "Race_White": "White vs Black race", "Race_Other": "Other or unknown vs Black race"}

    def _term_table(result):
        _ci = result.conf_int(alpha=0.05)
        _rows = []
        for _term in result.params.index:
            _low, _high = _ci.loc[_term, 0], _ci.loc[_term, 1]
            _intercept = _term == "const"
            _rows.append([_term_labels.get(_term, _term), rnd(result.params[_term], 4), rnd(result.bse[_term], 4),
                          f"{rnd(_low, 4)} to {rnd(_high, 4)}",
                          "—" if _intercept else rnd(np.exp(result.params[_term]), 2),
                          "—" if _intercept else f"{rnd(np.exp(_low), 2)} to {rnd(np.exp(_high), 2)}",
                          ptxt(result.pvalues[_term])])
        return pd.DataFrame(_rows, columns=["Term", "Coefficient", "Standard error", "Coefficient 95% CI",
                                            "Odds ratio", "Odds ratio 95% CI", "P value"])

    _models = [("Unadjusted model", _crude), ("Primary adjusted model", primary),
               ("Extended-comorbidity sensitivity model", extended)]
    s1_unadjusted, s1_primary, s1_sensitivity = [_term_table(_model["result"]) for _, _model in _models]
    s1_fit = pd.DataFrame([[_name, f"{_model['n']:,}", f"{_model['events']:,}", str(_model["parameters"]),
                            f"{len(prepared) - _model['n']:,}", rnd(_model["result"].llf, 4),
                            rnd(_model["result"].llnull, 4), rnd(_model["result"].llr, 4),
                            str(int(_model["result"].df_model)), ptxt(_model["result"].llr_pvalue),
                            rnd(_model["result"].aic, 4), rnd(_model["result"].bic, 4),
                            rnd(_model["result"].prsquared, 6)] for _name, _model in _models],
                          columns=["Model", "Patients", "Documented PCC", "Parameters including the intercept",
                                   "Excluded for missing covariates", "Log likelihood", "Null log likelihood",
                                   "Likelihood-ratio chi-square", "Likelihood-ratio degrees of freedom",
                                   "Likelihood-ratio P value", "Akaike information criterion",
                                   "Bayesian information criterion", "McFadden pseudo-R²"])
    mo.vstack([mo.md("**Unadjusted model**"), mo.ui.table(s1_unadjusted, selection=None),
               mo.md("**Primary adjusted model**"), mo.ui.table(s1_primary, selection=None),
               mo.md("**Extended-comorbidity sensitivity model**"), mo.ui.table(s1_sensitivity, selection=None),
               mo.md("**Model fit**"), mo.ui.table(s1_fit, selection=None)])
    return s1_fit, s1_primary, s1_sensitivity, s1_unadjusted


@app.cell
def save_explained(mo):
    mo.md(r"""
    ## 9. Save the aggregate tables (optional)

    When `--out FOLDER` is given, the tables above are written as CSV files. Only
    aggregate results are written by this export cell; it does not write patient-level records.
    Keep outputs and notebook sessions local, and obtain disclosure approval before any sharing.
    """)
    return


@app.cell
def save_tables(Path, black_p, mo, model_summary, ptxt, s1_fit, s1_primary, s1_sensitivity, s1_unadjusted,
                sensitivity_table, table_1, table_2, table_3, unadjusted):
    out_arg = mo.cli_args().get("out")
    mo.stop(not out_arg, mo.md("No `--out` folder given; nothing saved."))
    out_dir = Path(out_arg).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = {"table1.csv": table_1, "table2.csv": table_2, "table3.csv": table_3,
               "unadjusted_estimates.csv": unadjusted, "model_summary.csv": model_summary,
               "sensitivity_model.csv": sensitivity_table, "s1_unadjusted_model.csv": s1_unadjusted,
               "s1_primary_model.csv": s1_primary, "s1_sensitivity_model.csv": s1_sensitivity,
               "s1_model_fit.csv": s1_fit}
    for _file_name, _frame in outputs.items():
        _frame.to_csv(out_dir / _file_name, index=False)
    (out_dir / "black_vs_nonblack_p.txt").write_text(ptxt(black_p) + "\n")
    mo.md(f"Saved {len(outputs) + 1} aggregate files to `{out_dir}`.")
    return


if __name__ == "__main__":
    app.run()
