"""Build ICU-day covariates used in the time-varying adherence sensitivity."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import duckdb


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived"
OUT = DERIVED / "day_level_time_varying_covariates.parquet"
MIMIC = Path(r"D:\DATA2\mimic-iv-3.1\mimic-iv-3.1")


def main() -> None:
    stay = pd.read_parquet(
        DERIVED / "final_main_analysis_stay.parquet",
        columns=["stay_id", "intime", "outtime"],
    )
    stay_ids = set(stay["stay_id"].astype(int))
    stay["intime"] = pd.to_datetime(stay["intime"])

    con = duckdb.connect()
    con.execute("SET threads TO 12")
    final_path = (
        DERIVED / "final_main_analysis_stay.parquet"
    ).as_posix()
    chart_data = con.execute(
        f"""
        WITH c AS (
            SELECT stay_id, intime,
                   intime + INTERVAL '7 days' AS win_end
            FROM read_parquet('{final_path}')
        )
        SELECT c.stay_id, ce.charttime, ce.itemid, ce.valuenum,
               c.intime
        FROM c
        JOIN read_csv_auto(
            '{(MIMIC / 'icu' / 'chartevents.csv.gz').as_posix()}',
            header=true
        ) ce
          ON ce.stay_id = c.stay_id
         AND ce.charttime >= c.intime
         AND ce.charttime < c.win_end
         AND ce.valuenum IS NOT NULL
        WHERE ce.itemid IN (228096, 220739, 223900, 223901, 226755)
        """
    ).df()
    chart_data["charttime"] = pd.to_datetime(chart_data["charttime"])
    chart_data["intime"] = pd.to_datetime(chart_data["intime"])
    chart_data["icu_day"] = (
        (chart_data["charttime"] - chart_data["intime"]).dt.total_seconds()
        // 86400
        + 1
    ).astype(int)
    chart_data = chart_data.loc[chart_data["icu_day"].between(1, 7)]

    rass = chart_data.loc[
        (chart_data["itemid"] == 228096)
        & chart_data["valuenum"].between(-5, 4)
    ]
    rass_daily = (
        rass.groupby(["stay_id", "icu_day"], as_index=False)
        .agg(
            daily_rass_min=("valuenum", "min"),
            daily_rass_mean=("valuenum", "mean"),
            daily_rass_records=("valuenum", "size"),
        )
    )

    gcs_items = chart_data.loc[
        chart_data["itemid"].isin([220739, 223900, 223901, 226755])
    ].copy()
    gcs_items["component"] = gcs_items["itemid"].map(
        {220739: "eye", 223900: "verbal", 223901: "motor"}
    )
    gcs_components = (
        gcs_items.groupby(["stay_id", "icu_day", "component"])["valuenum"]
        .min()
        .unstack()
    )
    for component in ("eye", "verbal", "motor"):
        if component not in gcs_components:
            gcs_components[component] = np.nan
    gcs_daily = (
        gcs_components[["eye", "verbal", "motor"]]
        .dropna()
        .sum(axis=1)
        .rename("daily_gcs_min")
        .reset_index()
        .rename(columns={"level_2": "icu_day"})
    )
    if "icu_day" not in gcs_daily.columns:
        gcs_daily = gcs_daily.reset_index().rename(
            columns={"level_2": "icu_day"}
        )[["stay_id", "icu_day", "daily_gcs_min"]]
    gcs_total = (
        chart_data.loc[
            (chart_data["itemid"] == 226755)
            & chart_data["valuenum"].between(3, 15)
        ]
        .groupby(["stay_id", "icu_day"], as_index=False)["valuenum"]
        .min()
        .rename(columns={"valuenum": "daily_gcs_total_recorded"})
    )
    gcs_daily = gcs_total.merge(
        gcs_daily, on=["stay_id", "icu_day"], how="outer"
    )
    gcs_daily["daily_gcs_min"] = gcs_daily["daily_gcs_min"].fillna(
        gcs_daily["daily_gcs_total_recorded"]
    )
    gcs_daily = gcs_daily[["stay_id", "icu_day", "daily_gcs_min"]]

    hourly = pd.read_parquet(
        DERIVED / "mimic_source_faithful_eligibility_hourly.parquet",
        columns=[
            "stay_id",
            "bin_start",
            "avg_map",
            "lactate",
            "last_ne_dose_last_6_hours",
            "min_fio2",
            "max_peep",
        ],
    )
    hourly = hourly.loc[hourly["stay_id"].isin(stay_ids)].copy()
    hourly["bin_start"] = pd.to_datetime(hourly["bin_start"])
    hourly = hourly.merge(
        stay, on="stay_id", how="left", validate="many_to_one"
    )
    hourly["icu_day"] = (
        (hourly["bin_start"] - hourly["intime"]).dt.total_seconds() // 86400 + 1
    ).astype(int)
    hourly = hourly.loc[hourly["icu_day"].between(1, 7)]
    physiology = (
        hourly.groupby(["stay_id", "icu_day"], as_index=False)
        .agg(
            daily_map_min=("avg_map", "min"),
            daily_lactate_max=("lactate", "max"),
            daily_ne_max=("last_ne_dose_last_6_hours", "max"),
            daily_fio2_min=("min_fio2", "min"),
            daily_peep_max=("max_peep", "max"),
        )
    )

    activity = pd.read_parquet(
        DERIVED / "preliminary_activity_state_days.parquet"
    )
    activity = activity.loc[
        activity["stay_id"].isin(stay_ids)
        & activity["icu_day"].between(1, 7),
        ["stay_id", "icu_day", "n_primary_records"],
    ]

    daily = activity.merge(
        rass_daily, on=["stay_id", "icu_day"], how="left", validate="one_to_one"
    )
    daily = daily.merge(
        gcs_daily, on=["stay_id", "icu_day"], how="left", validate="one_to_one"
    )
    daily = daily.merge(
        physiology,
        on=["stay_id", "icu_day"],
        how="left",
        validate="one_to_one",
    )
    daily = daily.merge(
        stay[["stay_id", "intime"]],
        on="stay_id",
        how="left",
        validate="many_to_one",
    )
    daily["day_start"] = daily["intime"] + pd.to_timedelta(
        daily["icu_day"] - 1, unit="D"
    )
    daily["weekend"] = daily["day_start"].dt.day_of_week.ge(5).astype(int)
    daily = daily.drop(columns=["intime", "day_start"])
    daily.to_parquet(OUT, index=False)
    summary = {
        "rows": len(daily),
        "stays": int(daily["stay_id"].nunique()),
        "rass_available": int(daily["daily_rass_min"].notna().sum()),
        "gcs_available": int(daily["daily_gcs_min"].notna().sum()),
        "physiology_available": int(daily["daily_map_min"].notna().sum()),
    }
    print(summary)
    print(OUT)


if __name__ == "__main__":
    main()
