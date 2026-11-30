#!/usr/bin/env python3
"""Fig 1: percentage of patients with documented post-COVID syndrome by alcohol classifier status.

Reads only the aggregate counts in `table2.csv`, written by `audcovid_analysis.py --out FOLDER`.
Bars show the percentage in each group; error bars are Wilson 95% confidence intervals.

Output follows the PLOS figure requirements: TIFF with LZW compression, RGB, 600 dpi,
5.2 x 3.6 in, Arial. If Arial is not installed, matplotlib substitutes another font and the
figure will not be pixel-identical to the published one.

Run with:  python make_figure1.py --results results/
"""
from pathlib import Path
import argparse
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402
from statsmodels.stats.proportion import proportion_confint  # noqa: E402

GROUPS = [("Alcohol classifier\npositive", "Alcohol classifier positive"),
          ("Alcohol classifier\nnegative", "Alcohol classifier negative")]


def count(cell):
    """Return the count from a Table 2 cell written as 'n (%)'."""
    match = re.fullmatch(r"([\d,]+) \(\d+\.\d\)", str(cell).strip())
    if not match:
        raise ValueError("table2.csv is not in the format written by audcovid_analysis.py")
    return int(match.group(1).replace(",", ""))


def read_counts(results):
    table = pd.read_csv(Path(results) / "table2.csv", dtype=str).set_index("Outcome")
    counts = []
    for label, column in GROUPS:
        events = count(table.loc["Documented PCC, n (%)", column])
        counts.append((label, events, events + count(table.loc["No documented PCC, n (%)", column])))
    return counts


def draw(groups, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tif, preview, scratch = out_dir / "Fig1.tif", out_dir / "Fig1_preview.png", out_dir / "Fig1.tmp.png"
    pct, lo, hi = [], [], []
    for _, k, n in groups:
        a, b = proportion_confint(k, n, alpha=0.05, method="wilson")
        pct.append(100 * k / n)
        lo.append(100 * (k / n - a))
        hi.append(100 * (b - k / n))
    plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    bars = ax.bar([g[0] for g in groups], pct, yerr=[lo, hi], capsize=6, width=0.55,
                  color=["#0072B2", "#999999"], edgecolor="black", linewidth=0.6, error_kw={"linewidth": 0.8})
    for bar, (_, k, n), p in zip(bars, groups, pct):
        ax.text(bar.get_x() + bar.get_width() / 2, 0.15, f"{k:,}/{n:,}\n({p:.1f}%)", ha="center", va="bottom",
                fontsize=9, color="white")
    ax.set_ylabel("Patients with post-COVID syndrome\nwithin 12 months after discharge, %")
    ax.set_ylim(0, max(p + h for p, h in zip(pct, hi)) * 1.25)
    ax.tick_params(axis="both", labelsize=9)
    fig.tight_layout()
    fig.savefig(preview, dpi=150)
    fig.savefig(scratch, dpi=600)
    plt.close(fig)
    Image.open(scratch).convert("RGB").save(tif, format="TIFF", compression="tiff_lzw", dpi=(600, 600))
    scratch.unlink()
    return tif


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", required=True, help="Folder containing table2.csv from the notebook")
    parser.add_argument("--out", help="Folder for Fig1.tif and Fig1_preview.png (default: the results folder)")
    args = parser.parse_args()
    tif = draw(read_counts(args.results), args.out or args.results)
    width, height = Image.open(tif).size
    print(f"Wrote {tif}: {width / 600:.2f} x {height / 600:.2f} in at 600 dpi, LZW TIFF")


if __name__ == "__main__":
    main()
