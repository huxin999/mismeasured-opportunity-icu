from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "derived" / "candidate_opportunity_full_structured_annotation.parquet"
OUTPUT_JSON = ROOT / "outputs" / "analysis" / "aci_cross_field_performance.json"
OUTPUT_CSV = ROOT / "outputs" / "analysis" / "aci_cross_field_performance.csv"
SEED = 20261226
BOOTSTRAPS = 10000


def metrics(tp, fn, fp, tn):
    tp, fn, fp, tn = map(float, (tp, fn, fp, tn))
    sens = tp / (tp + fn) if tp + fn else np.nan
    spec = tn / (tn + fp) if tn + fp else np.nan
    ppv = tp / (tp + fp) if tp + fp else np.nan
    npv = tn / (tn + fn) if tn + fn else np.nan
    agreement = (tp + tn) / (tp + fn + fp + tn)
    observed = agreement
    expected = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / (
        (tp + fn + fp + tn) ** 2
    )
    kappa = (observed - expected) / (1 - expected) if expected < 1 else np.nan
    return {
        "sensitivity": sens,
        "specificity": spec,
        "ppv": ppv,
        "npv": npv,
        "agreement": agreement,
        "kappa": kappa,
    }


def cluster_bootstrap(df: pd.DataFrame, marker: str, rng: np.random.Generator):
    d = df.loc[df["activity_state"].isin(["S1", "S3"])].copy()
    d["marker"] = d[marker].astype(int)
    # One row per stay; order is fixed across bootstrap draws.
    grp = (
        d.groupby(["stay_id", "activity_state", "marker"], observed=True)
        .size()
        .unstack([1, 2], fill_value=0)
    )
    stays = grp.index.to_numpy()
    # Ensure all four cells exist in the grouped matrix.
    for col in [
        ("S3", 1),
        ("S3", 0),
        ("S1", 1),
        ("S1", 0),
    ]:
        if col not in grp.columns:
            grp[col] = 0
    tp_s = grp[("S3", 1)].to_numpy(dtype=np.int64)
    fn_s = grp[("S3", 0)].to_numpy(dtype=np.int64)
    fp_s = grp[("S1", 1)].to_numpy(dtype=np.int64)
    tn_s = grp[("S1", 0)].to_numpy(dtype=np.int64)
    nstays = len(stays)

    point_counts = (
        int(tp_s.sum()),
        int(fn_s.sum()),
        int(fp_s.sum()),
        int(tn_s.sum()),
    )
    point = metrics(*point_counts)
    draws = {key: np.empty(BOOTSTRAPS, dtype=float) for key in point}
    for b in range(BOOTSTRAPS):
        idx = rng.integers(0, nstays, nstays)
        vals = metrics(
            tp_s[idx].sum(),
            fn_s[idx].sum(),
            fp_s[idx].sum(),
            tn_s[idx].sum(),
        )
        for key in draws:
            draws[key][b] = vals[key]
    result = {
        "marker": marker,
        "analytic_days": int(tp_s.sum() + fn_s.sum() + fp_s.sum() + tn_s.sum()),
        "analytic_stays": int(nstays),
        "cells": {
            "tp_S3_marker_positive": point_counts[0],
            "fn_S3_marker_negative": point_counts[1],
            "fp_S1_marker_positive": point_counts[2],
            "tn_S1_marker_negative": point_counts[3],
        },
        "point_estimates": point,
        "cluster_bootstrap_95_ci": {
            key: [float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))]
            for key, vals in draws.items()
        },
    }
    return result


def main():
    df = pd.read_parquet(INPUT)
    if len(df) != 3699:
        raise ValueError(f"Unexpected row count: {len(df)}")
    if set(df["activity_state"]) != {"S1", "S2", "S3"}:
        raise ValueError("Unexpected activity states")
    rng = np.random.default_rng(SEED)
    results = [
        cluster_bootstrap(df, "direct_oob_evidence", rng),
        cluster_bootstrap(df, "composite_chart_support", rng),
    ]
    payload = {
        "seed": SEED,
        "bootstrap_replicates": BOOTSTRAPS,
        "resampling_unit": "stay_id, retaining all candidate days within resampled stays",
        "population": "Record-complete main-analysis candidate days; S2 excluded as an indeterminate state for binary state discrimination",
        "reference_interpretation": "Structured cross-field marker, not a clinical gold standard",
        "results": results,
    }
    OUTPUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    rows = []
    for result in results:
        for metric, estimate in result["point_estimates"].items():
            lo, hi = result["cluster_bootstrap_95_ci"][metric]
            rows.append(
                {
                    "marker": result["marker"],
                    "metric": metric,
                    "estimate": estimate,
                    "ci_lower": lo,
                    "ci_upper": hi,
                    "analytic_days": result["analytic_days"],
                    "analytic_stays": result["analytic_stays"],
                }
            )
    pd.DataFrame(rows).to_csv(OUTPUT_CSV, index=False)
    print(OUTPUT_JSON)


if __name__ == "__main__":
    main()
