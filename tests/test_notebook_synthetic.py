"""End-to-end tests on SYNTHETIC data, plus a guard that no data files are tracked.

Run with:  python -m pytest tests/
"""
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "synthetic"))
from make_synthetic_workbook import make_workbook  # noqa: E402

DATA_SUFFIXES = {".xlsx", ".xls", ".csv", ".tsv", ".parquet", ".feather", ".sav", ".dta", ".rds", ".rdata",
                 ".pkl", ".pickle", ".db", ".sqlite", ".json", ".txt"}
ALLOWED_TEXT = {"requirements.txt"}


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
                "sensitivity_model.csv", "black_vs_nonblack_p.txt"}
    assert expected <= {p.name for p in outputs.iterdir()}


def test_table_shapes(outputs):
    assert len(pd.read_csv(outputs / "table2.csv")) == 2
    table3 = pd.read_csv(outputs / "table3.csv")
    assert len(table3) == 11 and table3["Variable"].iloc[0].startswith("Alcohol classifier positive")
    assert len(pd.read_csv(outputs / "sensitivity_model.csv")) == 4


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


def test_no_data_files_tracked():
    tracked = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    data = [f for f in tracked if Path(f).suffix.lower() in DATA_SUFFIXES and Path(f).name not in ALLOWED_TEXT]
    assert not data, f"Data-like files are tracked: {data}"
