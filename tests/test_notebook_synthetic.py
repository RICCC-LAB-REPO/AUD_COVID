"""End-to-end tests on SYNTHETIC data, plus a guard that no data files are tracked.

Run with:  python -m pytest tests/
"""
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "synthetic"))
from make_synthetic_workbook import make_workbook  # noqa: E402

DATA_SUFFIXES = {".xlsx", ".xls", ".csv", ".tsv", ".parquet", ".feather", ".sav", ".dta", ".rds", ".rdata",
                 ".pkl", ".pickle", ".db", ".sqlite", ".json", ".txt", ".tif", ".tiff", ".png"}
ALLOWED_TEXT = {"requirements.txt", "requirements-figure.txt"}


@pytest.fixture(scope="module")
def outputs(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("synthetic")
    workbook = tmp / "workbook_SYNTHETIC.xlsx"
    subprocess.run([sys.executable, str(REPO / "synthetic" / "make_synthetic_workbook.py"), "--out", str(workbook)],
                   check=True)
    out = tmp / "results"
    run = subprocess.run([sys.executable, str(REPO / "audcovid_analysis.py"), "--workbook", str(workbook), "--out", str(out)],
                         capture_output=True, text=True, timeout=600)
    assert run.returncode == 0, run.stderr[-2000:]
    return out


def test_synthetic_workbook_structure():
    prepared, source = make_workbook(n=500, seed=1)
    assert len(prepared) == len(source) == 500
    assert set(prepared["Alcohol"]) <= {0, 1} and set(prepared["Postcovid"]) <= {0, 1}
    assert set(prepared["Race"]) <= {1, 2, 3}
    black = source["race_name"] == "Black or African American"
    assert (prepared.loc[black, "Race"] == 1).all()


def test_all_aggregate_outputs_written(outputs):
    expected = {"table1.csv", "table2.csv", "table3.csv", "unadjusted_estimates.csv", "model_summary.csv",
                "sensitivity_model.csv", "black_vs_nonblack_p.txt", "s1_unadjusted_model.csv",
                "s1_primary_model.csv", "s1_sensitivity_model.csv", "s1_model_fit.csv"}
    assert expected <= {p.name for p in outputs.iterdir()}


def test_table_shapes(outputs):
    assert len(pd.read_csv(outputs / "table2.csv")) == 2
    table3 = pd.read_csv(outputs / "table3.csv")
    assert len(table3) == 11 and table3["Variable"].iloc[0].startswith("Alcohol classifier positive")
    assert len(pd.read_csv(outputs / "sensitivity_model.csv")) == 4


def test_full_regression_results_match_reported_tables(outputs):
    """S1 Appendix tables come from the same fits as Table 3, the unadjusted OR, and the sensitivity table."""
    crude = pd.read_csv(outputs / "s1_unadjusted_model.csv", dtype=str)
    primary = pd.read_csv(outputs / "s1_primary_model.csv", dtype=str)
    extended = pd.read_csv(outputs / "s1_sensitivity_model.csv", dtype=str)
    assert [len(crude), len(primary), len(extended)] == [2, 12, 15]
    for table in (crude, primary, extended):
        assert table["Term"].iloc[0] == "Intercept" and table["Odds ratio"].iloc[0] == "—"
        assert table["Term"].iloc[1] == "Alcohol classifier positive vs negative"
    unadjusted = pd.read_csv(outputs / "unadjusted_estimates.csv", dtype=str).iloc[0]
    assert crude["Odds ratio"].iloc[1] == unadjusted["Value"]
    assert crude["Odds ratio 95% CI"].iloc[1] == f"{unadjusted['Lower 95% CI']} to {unadjusted['Upper 95% CI']}"
    table3 = pd.read_csv(outputs / "table3.csv", dtype=str)
    alcohol = primary.iloc[1]
    assert table3["Adjusted OR (95% CI)"].iloc[0] == (
        f"{alcohol['Odds ratio']} ({alcohol['Odds ratio 95% CI'].replace(' to ', '–')})")
    assert table3["P value"].iloc[0] == alcohol["P value"]
    fit = pd.read_csv(outputs / "s1_model_fit.csv", dtype=str)
    assert fit["Parameters including the intercept"].tolist() == ["2", "12", "15"]
    summary = pd.read_csv(outputs / "model_summary.csv", dtype=str).set_index("Measure")["Value"]
    assert fit["Patients"].iloc[1] == summary["Patients in the model (complete covariate data)"]


def test_figure_1_is_drawn_from_table_2(outputs, tmp_path):
    pytest.importorskip("matplotlib")
    from PIL import Image

    run = subprocess.run([sys.executable, str(REPO / "make_figure1.py"), "--results", str(outputs), "--out",
                          str(tmp_path)], capture_output=True, text=True, timeout=300)
    assert run.returncode == 0, run.stderr[-2000:]
    image = Image.open(tmp_path / "Fig1.tif")
    assert image.mode == "RGB" and image.info["compression"] == "tiff_lzw"
    assert [round(float(d)) for d in image.info["dpi"]] == [600, 600]
    assert 2.63 <= image.size[0] / 600 <= 7.5
    assert (tmp_path / "Fig1_preview.png").is_file() and not (tmp_path / "Fig1.tmp.png").exists()


def test_figure_1_rejects_unexpected_table(tmp_path):
    pytest.importorskip("matplotlib")
    (tmp_path / "table2.csv").write_text("Outcome,Alcohol classifier positive,Alcohol classifier negative\n"
                                         '"Documented PCC, n (%)",twelve,3 (1.0)\n'
                                         '"No documented PCC, n (%)",5 (2.0),7 (3.0)\n')
    run = subprocess.run([sys.executable, str(REPO / "make_figure1.py"), "--results", str(tmp_path)],
                         capture_output=True, text=True, timeout=120)
    assert run.returncode != 0 and not (tmp_path / "Fig1.tif").exists()


def test_model_summary_consistent(outputs):
    summary = pd.read_csv(outputs / "model_summary.csv", dtype=str).set_index("Measure")["Value"]
    total = int(summary["Patients in the analysis file"].replace(",", ""))
    in_model = int(summary["Patients in the model (complete covariate data)"].replace(",", ""))
    excluded = int(summary["Patients excluded for missing covariates"].replace(",", ""))
    assert total == in_model + excluded
    assert summary["Parameters including the intercept"] == "12"


def test_outputs_are_aggregate_only(outputs):
    for file in outputs.glob("*.csv"):
        assert len(pd.read_csv(file)) <= 25, f"{file.name} looks patient-level"


@pytest.mark.parametrize("problem", ["source_order", "race_code", "diagnosis_code", "infinite_bmi"])
def test_invalid_workbook_is_rejected_before_frames_are_returned(tmp_path, problem):
    import marimo as mo
    import audcovid_analysis as notebook

    prepared, source = make_workbook(n=500, seed=1)
    if problem == "source_order":
        source = source.iloc[::-1].reset_index(drop=True)
    elif problem == "race_code":
        prepared.loc[0, "Race"] = 4
    elif problem == "diagnosis_code":
        prepared.loc[0, "DM"] = source.loc[0, "diabetes_mellitus"] = 2
    else:
        prepared.loc[0, "BMI"] = float("inf")
    workbook = tmp_path / "invalid_SYNTHETIC.xlsx"
    with pd.ExcelWriter(workbook) as writer:
        prepared.to_excel(writer, sheet_name="De-ID Data", index=False)
        source.to_excel(writer, sheet_name="Original Data", index=False)
    with pytest.raises(ValueError):
        notebook.load_data.run(Path=Path, mo=mo, pd=pd, workbook_box=SimpleNamespace(value=str(workbook)))


def test_explicit_missing_workbook_fails_without_reusing_outputs(tmp_path):
    out = tmp_path / "previous_results"
    out.mkdir()
    previous = out / "table1.csv"
    previous.write_text("previous report\\n")
    run = subprocess.run([sys.executable, str(REPO / "audcovid_analysis.py"), "--workbook",
                          str(tmp_path / "missing.xlsx"), "--out", str(out)], capture_output=True, text=True, timeout=60)
    assert run.returncode != 0
    assert previous.read_text() == "previous report\\n"


def test_variable_level_missingness_is_not_assumed_equal():
    import marimo as mo
    import audcovid_analysis as notebook

    prepared, source = make_workbook(n=500, seed=1)
    index = source.index[source["liver_disease"].notna()][:20]
    prepared.loc[index, "Liver"] = source.loc[index, "liver_disease"] = float("nan")
    _, defs = notebook.data_checks.run(mo=mo, pd=pd, prepared=prepared, source=source)
    missing = defs["missing"].set_index("Variable")["Patients with missing value"]
    assert missing["liver_disease"] == source["liver_disease"].isna().sum()
    assert missing["diabetes_mellitus"] == source["diabetes_mellitus"].isna().sum()
    assert missing["liver_disease"] > missing["diabetes_mellitus"]


def test_documented_unspecified_race_remains_unknown():
    import audcovid_analysis as notebook

    source = pd.DataFrame({"race_name": ["unspecified", "*unspecified", "White"]})
    _, defs = notebook.race_groups.run(pd=pd, source=source)
    assert defs["race"].tolist() == ["Unknown", "Unknown", "White"]
    assert defs["known_race"].tolist() == [False, False, True]


def test_sandbox_dependencies_match_article_environment():
    import re
    import tomllib

    source = (REPO / "audcovid_analysis.py").read_text()
    header = re.search(r"# /// script\n(.*?)# ///", source, re.S).group(1)
    metadata = tomllib.loads("\n".join(line.removeprefix("# ") for line in header.splitlines()))
    requirements = {line for line in (REPO / "requirements.txt").read_text().splitlines() if "==" in line}
    assert set(metadata["dependencies"]) == requirements


def test_no_data_files_tracked():
    tracked = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    data = [f for f in tracked if Path(f).suffix.lower() in DATA_SUFFIXES and Path(f).name not in ALLOWED_TEXT]
    assert not data, f"Data-like files are tracked: {data}"
