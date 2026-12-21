"""Structured chart validation of algorithm-defined candidate opportunity days.

The MIMIC-IV note module is not installed. This validation therefore uses
independent structured ICU fields and hospital POE rehabilitation orders. It
does not claim to measure whether a therapy session was actually delivered.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT = Path(r"D:\1219ICU")
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs" / "analysis"
RAW = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")

SEED = 20261221
SAMPLE_ALLOCATION = {"S1": 180, "S3": 67, "S2": 3}
CHART_ITEMIDS = (
    224082,  # Turn
    224084,  # Activity
    224086,  # Activity tolerance
    224093,  # Position
    227343,  # Ambulatory aid
    227345,  # Gait/Transferring
    229742,  # RN Daily Mobility Goal
    229633,  # AM-PAC Basic Mobility
    229634,  # AM-PAC Daily Activity
)


def wilson(successes: int, total: int, z: float = 1.959963984540054) -> list[float]:
    if total == 0:
        return [float("nan"), float("nan")]
    p = successes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    half = z * np.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return [float(max(0, center - half)), float(min(1, center + half))]


def cluster_bootstrap_ci(
    frame: pd.DataFrame,
    column: str,
    replicates: int = 2000,
    seed: int = SEED,
) -> list[float]:
    stays = frame["stay_id"].unique()
    grouped = {stay_id: group[column].to_numpy(float) for stay_id, group in frame.groupby("stay_id")}
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(replicates):
        sampled = rng.choice(stays, size=len(stays), replace=True)
        parts = [grouped[int(stay_id)] for stay_id in sampled]
        values.append(float(np.concatenate(parts).mean()))
    return [float(np.quantile(values, 0.025)), float(np.quantile(values, 0.975))]


def cluster_bootstrap_state_effect(
    frame: pd.DataFrame,
    column: str,
    replicates: int = 2000,
    seed: int = SEED,
) -> dict[str, list[float]]:
    def grouped(state: str) -> dict[int, np.ndarray]:
        subset = frame.loc[frame["activity_state"] == state]
        return {
            int(stay_id): group[column].to_numpy(float)
            for stay_id, group in subset.groupby("stay_id")
        }

    s1_groups = grouped("S1")
    s3_groups = grouped("S3")
    s1_stays = np.array(sorted(s1_groups), dtype=int)
    s3_stays = np.array(sorted(s3_groups), dtype=int)
    rng = np.random.default_rng(seed)
    differences = []
    ratios = []
    for _ in range(replicates):
        sample_s1 = rng.choice(s1_stays, size=len(s1_stays), replace=True)
        sample_s3 = rng.choice(s3_stays, size=len(s3_stays), replace=True)
        risk_s1 = float(
            np.concatenate([s1_groups[int(stay)] for stay in sample_s1]).mean()
        )
        risk_s3 = float(
            np.concatenate([s3_groups[int(stay)] for stay in sample_s3]).mean()
        )
        differences.append(risk_s3 - risk_s1)
        ratios.append(risk_s3 / risk_s1 if risk_s1 > 0 else np.nan)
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
    OUT.mkdir(parents=True, exist_ok=True)
    stay = pd.read_parquet(
        DERIVED / "final_main_analysis_stay.parquet",
        columns=[
            "stay_id",
            "subject_id",
            "hadm_id",
            "intime",
            "outtime",
            "age_at_icu",
            "gender",
            "first_careunit",
            "anchor_year_group",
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

    sampled_parts = []
    rng = np.random.default_rng(SEED)
    for order, (state, n) in enumerate(SAMPLE_ALLOCATION.items()):
        population = candidate.loc[candidate["activity_state"] == state].sort_values(
            ["stay_id", "icu_day"]
        )
        if len(population) < n:
            raise RuntimeError(f"Not enough {state} days for validation sample.")
        chosen_index = rng.choice(len(population), size=n, replace=False)
        part = population.iloc[np.sort(chosen_index)].copy()
        part["validation_stratum"] = state
        part["validation_stratum_order"] = order
        part["population_stratum_n"] = len(population)
        sampled_parts.append(part)
    sample = pd.concat(sampled_parts, ignore_index=True)
    sample["sample_stratum_n"] = sample["activity_state"].map(SAMPLE_ALLOCATION)
    sample["sample_design_weight"] = (
        sample["population_stratum_n"] / sample["sample_stratum_n"]
    )
    sample.to_parquet(
        DERIVED / "candidate_opportunity_validation_sample_250.parquet",
        index=False,
    )

    con = duckdb.connect()
    con.execute("SET threads=8")
    con.register("sample_stays", sample[["stay_id", "subject_id", "hadm_id"]].drop_duplicates())
    chart_cache = (
        DERIVED / "candidate_opportunity_validation_chartevents_250.parquet"
    )
    if chart_cache.exists():
        chart_events = pd.read_parquet(chart_cache)
    else:
        chart_path = str(RAW / "icu" / "chartevents.csv.gz")
        item_list = ",".join(str(itemid) for itemid in CHART_ITEMIDS)
        chart_events = con.execute(
            f"""
            SELECT c.subject_id, c.hadm_id, c.stay_id, c.charttime, c.itemid,
                   CAST(c.value AS VARCHAR) AS value, c.valueuom
            FROM read_csv_auto('{chart_path}', header=true) c
            JOIN sample_stays s USING(stay_id)
            WHERE c.itemid IN ({item_list})
            """
        ).df()
        chart_events["charttime"] = pd.to_datetime(chart_events["charttime"])
        chart_events.to_parquet(chart_cache, index=False)

    poe_cache = DERIVED / "candidate_opportunity_validation_poe_250.parquet"
    if poe_cache.exists():
        poe = pd.read_parquet(poe_cache)
    else:
        poe_path = str(RAW / "hosp" / "poe.csv.gz")
        poe = con.execute(
            f"""
            SELECT p.poe_id, p.poe_seq, p.subject_id, p.hadm_id, p.ordertime,
                   p.order_type, p.order_subtype, p.transaction_type,
                   p.order_status
            FROM read_csv_auto('{poe_path}', header=true) p
            JOIN sample_stays s USING(subject_id, hadm_id)
            WHERE p.order_subtype IN ('Physical Therapy','Occupational Therapy','Activity')
            """
        ).df()
        poe["ordertime"] = pd.to_datetime(poe["ordertime"])
        poe.to_parquet(poe_cache, index=False)

    annotations = []
    for row in sample.itertuples(index=False):
        start = row.day_start
        end = row.day_end
        ce = chart_events.loc[
            (chart_events["stay_id"] == row.stay_id)
            & (chart_events["charttime"] >= start)
            & (chart_events["charttime"] < end)
        ]
        po = poe.loc[
            (poe["hadm_id"] == row.hadm_id)
            & (poe["ordertime"] < end)
        ]

        def values(itemid: int) -> set[str]:
            return set(
                ce.loc[ce["itemid"] == itemid, "value"].dropna().astype(str)
            )

        position_values = values(224093)
        activity_values = values(224084)
        tolerance_values = values(224086)
        aid_values = values(227343)
        gait_values = values(227345)
        goal_values = values(229742)
        turn_values = values(224082)

        sitting_position = "Sitting" in position_values
        oob_goal = any(
            value.startswith(
                ("2c -", "3 -", "4 -", "5 -", "6 -", "7 -", "8 -")
            )
            for value in goal_values
        )
        ambulatory_aid = bool(
            aid_values
            & {
                "Nurse assist",
                "Walker",
                "Furniture",
                "Wheel chair",
                "Cane",
                "Crutches",
            }
        )
        gait_transfer_ability = bool(
            gait_values & {"Normal", "Weak", "Impaired"}
        )
        activity_tolerance = bool(
            tolerance_values & {"Tolerated Well", "Good", "Fair", "Poor"}
        )
        bed_rest_documented = (
            "Bed rest" in aid_values
            or "Bed rest" in gait_values
            or "Immobile" in gait_values
            or any(value.startswith("1 -") for value in goal_values)
        )
        am_pac_documented = bool(
            (
                ce["itemid"].isin([229633, 229634])
                & ce["value"].notna()
            ).any()
        )

        same_day_pt_ot = bool(
            po["order_subtype"]
            .isin(["Physical Therapy", "Occupational Therapy"])
            .any()
            & (
                po.loc[
                    po["order_subtype"].isin(
                        ["Physical Therapy", "Occupational Therapy"]
                    ),
                    "ordertime",
                ]
                >= start
            ).any()
        )
        pt_ot_on_or_before = bool(
            po["order_subtype"]
            .isin(["Physical Therapy", "Occupational Therapy"])
            .any()
        )
        activity_order_same_day = bool(
            po["order_subtype"].eq("Activity").any()
            and (po.loc[po["order_subtype"].eq("Activity"), "ordertime"] >= start).any()
        )

        specific_oob = bool(
            sitting_position
            or oob_goal
            or ambulatory_aid
            or gait_transfer_ability
        )
        broad_chart_supported = bool(
            specific_oob or pt_ot_on_or_before or activity_tolerance
        )
        composite_chart_support = bool(
            specific_oob or pt_ot_on_or_before
        )
        bedrest_only_without_support = bool(
            bed_rest_documented
            and not specific_oob
            and not pt_ot_on_or_before
        )

        annotations.append(
            {
                "stay_id": int(row.stay_id),
                "hadm_id": int(row.hadm_id),
                "subject_id": int(row.subject_id),
                "icu_day": int(row.icu_day),
                "activity_state": str(row.activity_state),
                "validation_stratum": str(row.validation_stratum),
                "sample_design_weight": float(row.sample_design_weight),
                "day_start": start,
                "day_end": end,
                "sitting_position": sitting_position,
                "oob_goal": oob_goal,
                "ambulatory_aid": ambulatory_aid,
                "gait_transfer_ability": gait_transfer_ability,
                "activity_tolerance": activity_tolerance,
                "am_pac_documented": am_pac_documented,
                "turn_documented": bool(turn_values),
                "bed_rest_documented": bed_rest_documented,
                "pt_ot_same_day": same_day_pt_ot,
                "pt_ot_on_or_before": pt_ot_on_or_before,
                "activity_order_same_day": activity_order_same_day,
                "specific_oob_evidence": specific_oob,
                "composite_chart_support": composite_chart_support,
                "unconfirmed_candidate": not composite_chart_support,
                "broad_chart_supported": broad_chart_supported,
                "bedrest_only_without_support": bedrest_only_without_support,
            }
        )

    annotated = pd.DataFrame(annotations)
    annotated.to_parquet(
        DERIVED / "candidate_opportunity_validation_annotations_250.parquet",
        index=False,
    )

    summary: dict = {
        "generated_at_utc": datetime.utcnow().isoformat() + "Z",
        "seed": SEED,
        "sample_unit": "candidate ICU day",
        "sample_size": int(len(annotated)),
        "sample_by_state": annotated["activity_state"].value_counts().to_dict(),
        "limitation": (
            "Structured chart validation only. The MIMIC-IV note module was "
            "not installed, so actual PT/OT session notes were unavailable."
        ),
        "definitions": {
            "specific_oob_evidence": (
                "Same ICU-day independent structured evidence of Sitting, an "
                "out-of-bed/transfer/standing/walking RN goal, an ambulatory "
                "aid, or non-bed-rest gait/transfer ability."
            ),
            "composite_chart_support": (
                "Specific out-of-bed evidence or a PT/OT order on or before the day."
            ),
            "unconfirmed_candidate": (
                "No specific out-of-bed evidence and no PT/OT order on or before "
                "the day; this is absence of corroboration, not proof of a false "
                "positive."
            ),
            "broad_chart_supported": (
                "Specific out-of-bed evidence, PT/OT order on or before the day, "
                "or same-day activity-tolerance documentation. Retained only as a "
                "non-specific exploratory flag because activity tolerance was "
                "recorded on virtually every sampled day."
            ),
            "bedrest_only_without_support": (
                "Bed-rest/immobile documentation without specific out-of-bed "
                "evidence or a PT/OT order."
            ),
        },
        "by_state": {},
    }
    for state in ("S1", "S2", "S3"):
        frame = annotated.loc[annotated["activity_state"] == state]
        state_result = {"n": int(len(frame))}
        for column in (
            "specific_oob_evidence",
            "composite_chart_support",
            "unconfirmed_candidate",
            "broad_chart_supported",
            "pt_ot_on_or_before",
            "pt_ot_same_day",
            "activity_order_same_day",
            "bedrest_only_without_support",
        ):
            successes = int(frame[column].sum())
            state_result[column] = {
                "n": successes,
                "proportion": successes / len(frame) if len(frame) else None,
                "wilson_95_ci": wilson(successes, len(frame)),
                "cluster_bootstrap_95_ci": cluster_bootstrap_ci(frame, column)
                if len(frame) > 1
                else None,
            }
        summary["by_state"][state] = state_result

    candidate_main = annotated.loc[annotated["activity_state"].isin(["S1", "S2", "S3"])].copy()
    for column in (
        "specific_oob_evidence",
        "composite_chart_support",
        "unconfirmed_candidate",
        "bedrest_only_without_support",
    ):
        values = candidate_main[column].to_numpy(float)
        weights = candidate_main["sample_design_weight"].to_numpy(float)
        summary.setdefault("weighted_all_candidate_days", {})[column] = {
            "estimate": float(np.average(values, weights=weights)),
            "unweighted_n": int(values.sum()),
        }

    s1 = annotated.loc[annotated["activity_state"] == "S1"]
    s3 = annotated.loc[annotated["activity_state"] == "S3"]
    for column in ("specific_oob_evidence", "composite_chart_support"):
        risk_s1 = float(s1[column].mean())
        risk_s3 = float(s3[column].mean())
        summary.setdefault("S3_vs_S1", {})[column] = {
            "risk_s1": risk_s1,
            "risk_s3": risk_s3,
            "risk_difference": risk_s3 - risk_s1,
            "risk_ratio": risk_s3 / risk_s1 if risk_s1 > 0 else None,
            **cluster_bootstrap_state_effect(annotated, column),
        }

    summary_path = OUT / "candidate_opportunity_chart_validation_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(summary_path)


if __name__ == "__main__":
    main()
