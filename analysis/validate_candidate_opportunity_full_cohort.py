"""Full-cohort structured validation of all main-analysis candidate days."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(r"D:\1219ICU")
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"
RAW = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")
SEED = 20261221
ITEMS = (
    224082,
    224084,
    224086,
    224093,
    227343,
    227345,
    229742,
    229633,
    229634,
)


def cluster_bootstrap_ci(
    frame: pd.DataFrame,
    column: str,
    replicates: int = 2000,
) -> list[float]:
    stays = frame["stay_id"].unique()
    grouped = {
        int(stay_id): group[column].to_numpy(float)
        for stay_id, group in frame.groupby("stay_id")
    }
    rng = np.random.default_rng(SEED)
    values = []
    for _ in range(replicates):
        sampled = rng.choice(stays, size=len(stays), replace=True)
        values.append(
            float(np.concatenate([grouped[int(stay)] for stay in sampled]).mean())
        )
    return [float(np.quantile(values, 0.025)), float(np.quantile(values, 0.975))]


def cluster_effect_ci(
    frame: pd.DataFrame,
    column: str,
    replicates: int = 2000,
) -> dict[str, list[float]]:
    def groups(state: str) -> dict[int, np.ndarray]:
        subset = frame.loc[frame["activity_state"] == state]
        return {
            int(stay_id): group[column].to_numpy(float)
            for stay_id, group in subset.groupby("stay_id")
        }

    g1, g3 = groups("S1"), groups("S3")
    ids1 = np.array(sorted(g1), dtype=int)
    ids3 = np.array(sorted(g3), dtype=int)
    rng = np.random.default_rng(SEED + 1)
    differences, ratios = [], []
    for _ in range(replicates):
        s1 = rng.choice(ids1, size=len(ids1), replace=True)
        s3 = rng.choice(ids3, size=len(ids3), replace=True)
        r1 = float(np.concatenate([g1[int(stay)] for stay in s1]).mean())
        r3 = float(np.concatenate([g3[int(stay)] for stay in s3]).mean())
        differences.append(r3 - r1)
        ratios.append(r3 / r1 if r1 > 0 else np.nan)
    return {
        "risk_difference_95_ci": [
            float(np.quantile(differences, 0.025)),
            float(np.quantile(differences, 0.975)),
        ],
        "risk_ratio_95_ci": [
            float(np.nanquantile(ratios, 0.025)),
            float(np.nanquantile(ratios, 0.975)),
        ],
    }


def main() -> None:
    stay = pd.read_parquet(
        DERIVED / "final_main_analysis_stay.parquet",
        columns=[
            "stay_id",
            "subject_id",
            "hadm_id",
            "intime",
            "outtime",
            "anchor_year_group",
            "first_careunit",
        ],
    )
    days = pd.read_parquet(DERIVED / "preliminary_activity_state_days.parquet")
    candidate = days.loc[
        days["team_eligible_day"] & days["stay_id"].isin(set(stay["stay_id"]))
    ].merge(stay, on="stay_id", how="left", validate="many_to_one")
    candidate["day_start"] = candidate["intime"] + pd.to_timedelta(
        candidate["icu_day"] - 1, unit="D"
    )
    candidate["day_end"] = candidate["day_start"] + pd.Timedelta(days=1)

    con = duckdb.connect()
    con.execute("SET threads=8")
    con.register(
        "target_stays",
        stay[["stay_id", "subject_id", "hadm_id"]].drop_duplicates(),
    )
    item_list = ",".join(str(itemid) for itemid in ITEMS)
    chart_path = str(RAW / "icu" / "chartevents.csv.gz")
    chart_events = con.execute(
        f"""
        SELECT c.subject_id, c.hadm_id, c.stay_id, c.charttime, c.itemid,
               CAST(c.value AS VARCHAR) AS value
        FROM read_csv_auto('{chart_path}', header=true) c
        JOIN target_stays t USING(stay_id)
        WHERE c.itemid IN ({item_list})
        """
    ).df()
    chart_events["charttime"] = pd.to_datetime(chart_events["charttime"])

    poe_path = str(RAW / "hosp" / "poe.csv.gz")
    poe = con.execute(
        f"""
        SELECT p.poe_id, p.poe_seq, p.subject_id, p.hadm_id, p.ordertime,
               p.order_type, p.order_subtype, p.transaction_type,
               p.order_status
        FROM read_csv_auto('{poe_path}', header=true) p
        JOIN target_stays t USING(subject_id, hadm_id)
        WHERE p.order_subtype IN ('Physical Therapy','Occupational Therapy','Activity')
        """
    ).df()
    poe["ordertime"] = pd.to_datetime(poe["ordertime"])

    chart_groups = {
        int(stay_id): group for stay_id, group in chart_events.groupby("stay_id")
    }
    poe_groups = {
        int(hadm_id): group for hadm_id, group in poe.groupby("hadm_id")
    }
    rows = []
    for row in candidate.itertuples(index=False):
        start, end = row.day_start, row.day_end
        ce = chart_groups.get(int(row.stay_id), chart_events.iloc[0:0])
        ce = ce.loc[(ce["charttime"] >= start) & (ce["charttime"] < end)]
        po = poe_groups.get(int(row.hadm_id), poe.iloc[0:0])
        po = po.loc[po["ordertime"] < end]

        def vals(itemid: int) -> set[str]:
            return set(ce.loc[ce["itemid"] == itemid, "value"].dropna().astype(str))

        sitting = "Sitting" in vals(224093)
        oob_goal = any(
            value.startswith(("2c -", "3 -", "4 -", "5 -", "6 -", "7 -", "8 -"))
            for value in vals(229742)
        )
        ambulatory_aid = bool(
            vals(227343)
            & {"Nurse assist", "Walker", "Furniture", "Wheel chair", "Cane", "Crutches"}
        )
        gait_function = bool(vals(227345) & {"Normal", "Weak", "Impaired"})
        pt_ot = po["order_subtype"].isin(["Physical Therapy", "Occupational Therapy"])
        pt_ot_on_or_before = bool(pt_ot.any())
        pt_ot_same_day = bool(
            pt_ot.any()
            and (po.loc[pt_ot, "ordertime"] >= start).any()
        )
        direct_oob = bool(sitting or oob_goal or ambulatory_aid)
        specific_oob = bool(direct_oob or gait_function)
        composite = bool(specific_oob or pt_ot_on_or_before)
        rows.append(
            {
                "stay_id": int(row.stay_id),
                "hadm_id": int(row.hadm_id),
                "icu_day": int(row.icu_day),
                "activity_state": str(row.activity_state),
                "sitting_position": sitting,
                "oob_goal": oob_goal,
                "ambulatory_aid": ambulatory_aid,
                "gait_function": gait_function,
                "direct_oob_evidence": direct_oob,
                "specific_oob_evidence": specific_oob,
                "composite_chart_support": composite,
                "pt_ot_on_or_before": pt_ot_on_or_before,
                "pt_ot_same_day": pt_ot_same_day,
            }
        )
    annotated = pd.DataFrame(rows)
    annotated.to_parquet(
        DERIVED / "candidate_opportunity_full_structured_annotation.parquet",
        index=False,
    )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "validation_scope": "all main-analysis candidate days",
        "candidate_days": int(len(annotated)),
        "candidate_stays": int(annotated["stay_id"].nunique()),
        "by_state": {},
    }
    for state in ("S1", "S2", "S3"):
        frame = annotated.loc[annotated["activity_state"] == state]
        result = {"n": int(len(frame))}
        for column in (
            "direct_oob_evidence",
            "specific_oob_evidence",
            "composite_chart_support",
            "pt_ot_on_or_before",
            "pt_ot_same_day",
        ):
            n = int(frame[column].sum())
            result[column] = {
                "n": n,
                "proportion": n / len(frame),
                "cluster_bootstrap_95_ci": cluster_bootstrap_ci(frame, column),
            }
        summary["by_state"][state] = result

    for column in ("direct_oob_evidence", "specific_oob_evidence", "composite_chart_support"):
        r1 = float(annotated.loc[annotated["activity_state"] == "S1", column].mean())
        r3 = float(annotated.loc[annotated["activity_state"] == "S3", column].mean())
        summary.setdefault("S3_vs_S1", {})[column] = {
            "risk_s1": r1,
            "risk_s3": r3,
            "risk_difference": r3 - r1,
            "risk_ratio": r3 / r1 if r1 else None,
            **cluster_effect_ci(annotated, column),
        }

    s1 = annotated.loc[annotated["activity_state"] == "S1"]
    original_mro = int(len(s1))
    discordant_direct = int(s1["direct_oob_evidence"].sum())
    discordant_specific = int(s1["specific_oob_evidence"].sum())
    eligible = int(len(annotated))
    summary["opportunity_burden_sensitivity"] = {
        "eligible_days": eligible,
        "original_s1_days": original_mro,
        "original_mro_proportion": original_mro / eligible,
        "discordant_direct_oob_s1_days": discordant_direct,
        "mro_after_removing_direct_oob_s1_days": original_mro - discordant_direct,
        "mro_after_removing_direct_oob_proportion": (original_mro - discordant_direct) / eligible,
        "discordant_specific_oob_s1_days": discordant_specific,
        "mro_after_removing_specific_oob_s1_days": original_mro - discordant_specific,
        "mro_after_removing_specific_oob_proportion": (original_mro - discordant_specific) / eligible,
        "interpretation": (
            "These are sensitivity bounds after removing discordant S1 days. "
            "Absence of independent evidence was not reclassified as non-opportunity."
        ),
    }

    path = OUT / "candidate_opportunity_full_structured_validation_summary.json"
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
