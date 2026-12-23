#!/usr/bin/env python3
"""Risk-adjusted statistical modeling and policy scenario analysis.

Models:
  1. County Risk-Adjusted Preventable Hospitalizations (Observed-to-Expected O/E)
     - OLS with HC3 heteroskedasticity-robust SEs (plus WLS & log-rate sensitivity checks)
  2. CMS HRRP Readmission Penalty & Safety-Net Equity Audit
     - Hospital-clustered OLS (ERR) and Logistic Regression (ERR > 1.0 penalty risk)
     - Avoids circularity by excluding CMS Star Rating from the primary equity model
  3. Post-Pandemic ED Volume & Admission Conversion Summary (2019-2025)
  4. Illustrative Excess Preventable Hospitalization Cost-Savings Scenarios
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "warehouse" / "ca_healthcare.duckdb"
OUT_JSON = ROOT / "data" / "processed" / "model_results.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)


def clean_num(val):
    if val is None or (isinstance(val, float) and (np.isnan(val) or np.isinf(val))):
        return None
    return float(val)


def run_model1_county_oe(con: duckdb.DuckDBPyConnection) -> tuple[pd.DataFrame, dict]:
    df = con.execute("SELECT * FROM mart_county_overview ORDER BY county_name").df()
    # Filter to counties with valid (unsuppressed) PQI-90 risk-adjusted rate & covariates
    model_cols = [
        "pqi_overall_risk_adj_rate",
        "medi_cal_share_pct",
        "diabetes_pct",
        "copd_pct",
        "uninsured_pct",
        "food_insecurity_pct",
        "adult_population_18plus",
    ]
    sub = df.dropna(subset=model_cols).copy()
    sub = sub[sub["pqi_overall_risk_adj_rate"] > 0].copy()

    # Build a transparent, standardized SDOH & Chronic Burden Index (avoids r>0.90 collinearity)
    sdoh_components = ["diabetes_pct", "uninsured_pct", "food_insecurity_pct", "housing_insecurity_pct"]
    for col in sdoh_components:
        mu, sd = float(sub[col].mean()), float(sub[col].std(ddof=1))
        sub[f"z_{col}"] = (sub[col] - mu) / sd
    sub["sdoh_chronic_index"] = sub[[f"z_{col}" for col in sdoh_components]].mean(axis=1)

    # Parsimonious linear model: Medi-Cal share + composite SDOH/Chronic Index (VIF < 2.5!)
    predictors = ["medi_cal_share_pct", "sdoh_chronic_index"]
    X = sm.add_constant(sub[predictors])
    y = sub["pqi_overall_risk_adj_rate"]

    ols = sm.OLS(y, X).fit(cov_type="HC3")

    # VIF diagnostics
    vifs = {}
    for i, col in enumerate(predictors):
        vifs[col] = round(float(variance_inflation_factor(X.values, i + 1)), 2)

    # Sensitivity 1: Population-weighted WLS
    wls = sm.WLS(y, X, weights=np.sqrt(sub["adult_population_18plus"])).fit(cov_type="HC3")

    # Sensitivity 2: Log-rate OLS
    ols_log = sm.OLS(np.log(y), X).fit(cov_type="HC3")

    # Sensitivity 3: Larger counties only (adult pop >= 50,000)
    big = sub[sub["adult_population_18plus"] >= 50000].copy()
    ols_big = sm.OLS(
        big["pqi_overall_risk_adj_rate"],
        sm.add_constant(big[predictors]),
    ).fit(cov_type="HC3")

    # Sensitivity 4: Full un-collapsed 4-predictor diagnostic (shows why we used composite index)
    full_cols = ["medi_cal_share_pct", "diabetes_pct", "uninsured_pct", "food_insecurity_pct"]
    X_full = sm.add_constant(sub[full_cols])
    max_vif_full = round(
        max(float(variance_inflation_factor(X_full.values, i + 1)) for i in range(len(full_cols))), 2
    )

    # Also compute gap between raw observed vs HCAI age/sex risk-adjusted rate (illustrates demographic confounding)
    sub["obs_minus_risk_adj"] = sub["pqi_overall_obs_rate"] - sub["pqi_overall_risk_adj_rate"]

    # Compute Observed vs. Expected & O/E ratios
    sub["expected_pqi_rate"] = np.clip(ols.predict(X), a_min=50.0, a_max=None)
    sub["pqi_oe_ratio"] = sub["pqi_overall_risk_adj_rate"] / sub["expected_pqi_rate"]
    sub["pqi_residual"] = sub["pqi_overall_risk_adj_rate"] - sub["expected_pqi_rate"]
    resid_sd = float(sub["pqi_residual"].std(ddof=1))
    sub["pqi_residual_z"] = sub["pqi_residual"] / resid_sd if resid_sd > 0 else 0.0
    sub["raw_rank_worst"] = sub["pqi_overall_risk_adj_rate"].rank(ascending=False, method="min").astype(int)
    sub["oe_rank_worst"] = sub["pqi_oe_ratio"].rank(ascending=False, method="min").astype(int)
    sub["rank_shift_raw_to_oe"] = sub["raw_rank_worst"] - sub["oe_rank_worst"]

    def classify_oe(oe: float) -> str:
        if oe >= 1.15:
            return "Elevated Above Expected"
        if oe <= 0.85:
            return "Outperforming Expectations"
        return "In Line with Peers"

    sub["oe_status"] = sub["pqi_oe_ratio"].apply(classify_oe)

    # Merge back onto all 58 counties so suppressed/tiny counties are retained cleanly
    oe_cols = [
        "county_name",
        "sdoh_chronic_index",
        "expected_pqi_rate",
        "pqi_oe_ratio",
        "pqi_residual",
        "pqi_residual_z",
        "obs_minus_risk_adj",
        "raw_rank_worst",
        "oe_rank_worst",
        "rank_shift_raw_to_oe",
        "oe_status",
    ]
    out_df = df.merge(sub[oe_cols], on="county_name", how="left")
    out_df["oe_status"] = out_df["oe_status"].fillna("Suppressed / Small Sample")

    # Correlation between raw rank and O/E rank (shows how adjustment reshuffles rankings!)
    spearman_r = float(sub["raw_rank_worst"].corr(sub["oe_rank_worst"], method="spearman"))

    coef_rows = []
    label_map = {
        "const": "Intercept",
        "medi_cal_share_pct": "Medi-Cal Discharge Share (+1 pp)",
        "sdoh_chronic_index": "SDOH & Chronic Burden Index (+1 SD)",
    }
    ci = ols.conf_int()
    for term in X.columns:
        coef_rows.append({
            "term": term,
            "label": label_map.get(term, term),
            "coef": round(float(ols.params[term]), 2),
            "se_hc3": round(float(ols.bse[term]), 2),
            "ci_low": round(float(ci.loc[term, 0]), 2),
            "ci_high": round(float(ci.loc[term, 1]), 2),
            "p_value": round(float(ols.pvalues[term]), 4),
            "vif": vifs.get(term),
        })

    # Also build raw vs adjusted spotlight examples (counties shifting most)
    biggest_improved = (
        sub.sort_values("rank_shift_raw_to_oe", ascending=True)
        .head(5)[["county_name", "pqi_overall_risk_adj_rate", "expected_pqi_rate", "pqi_oe_ratio", "raw_rank_worst", "oe_rank_worst", "medi_cal_share_pct"]]
        .to_dict(orient="records")
    )
    biggest_elevated = (
        sub.sort_values("pqi_oe_ratio", ascending=False)
        .head(5)[["county_name", "pqi_overall_risk_adj_rate", "expected_pqi_rate", "pqi_oe_ratio", "raw_rank_worst", "oe_rank_worst", "medi_cal_share_pct"]]
        .to_dict(orient="records")
    )
    top_outperformers = (
        sub.sort_values("pqi_oe_ratio", ascending=True)
        .head(5)[["county_name", "pqi_overall_risk_adj_rate", "expected_pqi_rate", "pqi_oe_ratio", "raw_rank_worst", "oe_rank_worst", "medi_cal_share_pct"]]
        .to_dict(orient="records")
    )

    summary = {
        "n_counties_modeled": int(len(sub)),
        "n_counties_excluded_suppressed": int(len(df) - len(sub)),
        "pqi_year": int(sub["pqi_year"].max()),
        "r_squared": round(float(ols.rsquared), 3),
        "adj_r_squared": round(float(ols.rsquared_adj), 3),
        "wls_r_squared": round(float(wls.rsquared), 3),
        "log_ols_r_squared": round(float(ols_log.rsquared), 3),
        "large_counties_n": int(len(big)),
        "large_counties_r_squared": round(float(ols_big.rsquared), 3),
        "raw_vs_oe_spearman_rho": round(spearman_r, 3),
        "median_pqi_risk_adj_rate": round(float(sub["pqi_overall_risk_adj_rate"].median()), 1),
        "elevated_count": int((sub["oe_status"] == "Elevated Above Expected").sum()),
        "outperforming_count": int((sub["oe_status"] == "Outperforming Expectations").sum()),
        "coefficients": coef_rows,
        "sensitivity": {
            "wls_medi_cal_coef": round(float(wls.params["medi_cal_share_pct"]), 2),
            "wls_sdoh_index_coef": round(float(wls.params["sdoh_chronic_index"]), 2),
            "big_counties_medi_cal_coef": round(float(ols_big.params["medi_cal_share_pct"]), 2),
            "big_counties_sdoh_index_coef": round(float(ols_big.params["sdoh_chronic_index"]), 2),
            "max_vif_collapsed_model": max(vifs.values()),
            "max_vif_uncollapsed_4var": max_vif_full,
        },
        "biggest_elevated_oe": biggest_elevated,
        "top_outperformers_oe": top_outperformers,
        "biggest_rank_relief": biggest_improved,
    }
    return out_df, summary


def run_model2_hrrp_equity(con: duckdb.DuckDBPyConnection) -> dict:
    df = con.execute("SELECT * FROM mart_hospital_hrrp_equity").df()
    sub = df.dropna(
        subset=[
            "excess_readmission_ratio",
            "ownership_group",
            "condition_label",
            "county_medi_cal_share_pct",
            "county_diabetes_pct",
            "county_food_insecurity_pct",
        ]
    ).copy()
    sub["is_penalized_int"] = (sub["excess_readmission_ratio"] > 1.0).astype(int)
    sub["medi_cal_per10pp"] = sub["county_medi_cal_share_pct"] / 10.0
    sub["diabetes_per1pp"] = sub["county_diabetes_pct"]
    sub["food_insec_per1pp"] = sub["county_food_insecurity_pct"]

    # Primary non-circular, low-collinearity equity model (hospital-clustered SEs)
    # Note: diabetes/food_insecurity correlate r=0.92-0.96 with county Medi-Cal share,
    # so the primary model uses Medi-Cal share directly to prevent collinear sign-flips.
    formula_ols = (
        "excess_readmission_ratio ~ medi_cal_per10pp "
        "+ C(ownership_group, Treatment('Non-Profit')) + C(condition_label)"
    )
    ols = smf.ols(formula_ols, data=sub).fit(
        cov_type="cluster", cov_kwds={"groups": sub["ccn"]}
    )

    # Secondary clustered Logistic Regression for penalty risk (ERR > 1.0)
    formula_logit = (
        "is_penalized_int ~ medi_cal_per10pp "
        "+ C(ownership_group, Treatment('Non-Profit')) + C(condition_label)"
    )
    logit = smf.logit(formula_logit, data=sub).fit(
        disp=False, cov_type="cluster", cov_kwds={"groups": sub["ccn"]}
    )

    # Sensitivity check: swap Medi-Cal share for SDOH composite (diabetes z-score)
    sub["z_diabetes"] = (sub["county_diabetes_pct"] - sub["county_diabetes_pct"].mean()) / sub["county_diabetes_pct"].std(ddof=1)
    ols_sens = smf.ols(
        "excess_readmission_ratio ~ z_diabetes + C(ownership_group, Treatment('Non-Profit')) + C(condition_label)",
        data=sub,
    ).fit(cov_type="cluster", cov_kwds={"groups": sub["ccn"]})

    label_map = {
        "Intercept": "Intercept (Non-Profit, Heart Attack)",
        "medi_cal_per10pp": "County Medi-Cal Share (+10 pp)",
        "C(ownership_group, Treatment('Non-Profit'))[T.For-Profit]": "For-Profit vs. Non-Profit",
        "C(ownership_group, Treatment('Non-Profit'))[T.Government / Public]": "Government/Public vs. Non-Profit",
    }

    ols_rows = []
    ci_ols = ols.conf_int()
    for term in ["Intercept", "medi_cal_per10pp",
                 "C(ownership_group, Treatment('Non-Profit'))[T.For-Profit]",
                 "C(ownership_group, Treatment('Non-Profit'))[T.Government / Public]"]:
        if term in ols.params.index:
            ols_rows.append({
                "term": term,
                "label": label_map.get(term, term),
                "coef": round(float(ols.params[term]), 4),
                "ci_low": round(float(ci_ols.loc[term, 0]), 4),
                "ci_high": round(float(ci_ols.loc[term, 1]), 4),
                "p_value": round(float(ols.pvalues[term]), 4),
            })

    logit_rows = []
    ci_logit = logit.conf_int()
    for term in ["medi_cal_per10pp",
                 "C(ownership_group, Treatment('Non-Profit'))[T.For-Profit]",
                 "C(ownership_group, Treatment('Non-Profit'))[T.Government / Public]"]:
        if term in logit.params.index:
            logit_rows.append({
                "term": term,
                "label": label_map.get(term, term),
                "odds_ratio": round(float(np.exp(logit.params[term])), 2),
                "ci_low": round(float(np.exp(ci_logit.loc[term, 0])), 2),
                "ci_high": round(float(np.exp(ci_logit.loc[term, 1])), 2),
                "p_value": round(float(logit.pvalues[term]), 4),
            })

    # Descriptive summary by Star Rating (explicitly descriptive, not causal!)
    by_star = (
        sub.dropna(subset=["star_rating"])
        .groupby("star_rating")
        .agg(
            hospital_measures=("excess_readmission_ratio", "count"),
            hospitals=("ccn", "nunique"),
            mean_err=("excess_readmission_ratio", "mean"),
            penalized_pct=("is_penalized_int", lambda s: 100.0 * s.mean()),
            avg_county_medi_cal=("county_medi_cal_share_pct", "mean"),
        )
        .reset_index()
        .sort_values("star_rating")
    )
    by_star_list = [
        {
            "star_rating": int(r["star_rating"]),
            "hospitals": int(r["hospitals"]),
            "measures": int(r["hospital_measures"]),
            "mean_err": round(float(r["mean_err"]), 3),
            "penalized_pct": round(float(r["penalized_pct"]), 1),
            "avg_county_medi_cal": round(float(r["avg_county_medi_cal"]), 1),
        }
        for _, r in by_star.iterrows()
    ]

    # Descriptive summary by Medi-Cal quartile
    hosp_lvl = (
        sub.groupby("ccn")
        .agg(
            county_medi_cal_share_pct=("county_medi_cal_share_pct", "first"),
            mean_err=("excess_readmission_ratio", "mean"),
            any_penalty=("is_penalized_int", "max"),
            pct_penalized=("is_penalized_int", "mean"),
        )
        .reset_index()
    )
    hosp_lvl["medi_cal_quartile"] = pd.qcut(
        hosp_lvl["county_medi_cal_share_pct"], 4,
        labels=["Q1 Lowest Medi-Cal", "Q2 Low-Mid", "Q3 High-Mid", "Q4 Highest Medi-Cal"],
    )
    by_q = (
        hosp_lvl.groupby("medi_cal_quartile", observed=False)
        .agg(
            hospitals=("ccn", "count"),
            min_mc=("county_medi_cal_share_pct", "min"),
            max_mc=("county_medi_cal_share_pct", "max"),
            mean_err=("mean_err", "mean"),
            pct_measures_penalized=("pct_penalized", lambda s: 100.0 * s.mean()),
            pct_hospitals_any_penalty=("any_penalty", lambda s: 100.0 * s.mean()),
        )
        .reset_index()
    )
    by_q_list = [
        {
            "quartile": str(r["medi_cal_quartile"]),
            "hospitals": int(r["hospitals"]),
            "mc_range": f"{r['min_mc']:.1f}%–{r['max_mc']:.1f}%",
            "mean_err": round(float(r["mean_err"]), 3),
            "pct_measures_penalized": round(float(r["pct_measures_penalized"]), 1),
            "pct_hospitals_any_penalty": round(float(r["pct_hospitals_any_penalty"]), 1),
        }
        for _, r in by_q.iterrows()
    ]

    # Descriptive summary by condition
    by_cond = (
        sub.groupby("condition_label")
        .agg(
            hospitals=("ccn", "nunique"),
            mean_err=("excess_readmission_ratio", "mean"),
            penalized_pct=("is_penalized_int", lambda s: 100.0 * s.mean()),
            mean_pred_rate=("predicted_readm_rate", "mean"),
        )
        .reset_index()
        .sort_values("penalized_pct", ascending=False)
    )
    by_cond_list = [
        {
            "condition": str(r["condition_label"]),
            "hospitals": int(r["hospitals"]),
            "mean_err": round(float(r["mean_err"]), 3),
            "penalized_pct": round(float(r["penalized_pct"]), 1),
            "mean_pred_rate": round(float(r["mean_pred_rate"]), 1),
        }
        for _, r in by_cond.iterrows()
    ]

    # Descriptive summary by ownership group
    by_own = (
        sub.groupby("ownership_group")
        .agg(
            hospitals=("ccn", "nunique"),
            measures=("excess_readmission_ratio", "count"),
            mean_err=("excess_readmission_ratio", "mean"),
            penalized_pct=("is_penalized_int", lambda s: 100.0 * s.mean()),
            avg_medi_cal=("county_medi_cal_share_pct", "mean"),
        )
        .reset_index()
        .sort_values("penalized_pct", ascending=False)
    )
    by_own_list = [
        {
            "ownership_group": str(r["ownership_group"]),
            "hospitals": int(r["hospitals"]),
            "measures": int(r["measures"]),
            "mean_err": round(float(r["mean_err"]), 3),
            "penalized_pct": round(float(r["penalized_pct"]), 1),
            "avg_medi_cal": round(float(r["avg_medi_cal"]), 1),
        }
        for _, r in by_own.iterrows()
    ]

    return {
        "n_hospital_condition_rows": int(len(sub)),
        "n_unique_hospitals": int(sub["ccn"].nunique()),
        "n_suppressed_rows": int(df["is_suppressed"].sum()),
        "overall_penalized_pct": round(100.0 * float(sub["is_penalized_int"].mean()), 1),
        "pct_hospitals_any_penalty": round(100.0 * float(hosp_lvl["any_penalty"].mean()), 1),
        "ols_r_squared": round(float(ols.rsquared), 3),
        "ols_coefficients": ols_rows,
        "logit_odds_ratios": logit_rows,
        "sensitivity_diabetes_z_err_coef": round(float(ols_sens.params["z_diabetes"]), 4),
        "sensitivity_diabetes_z_p_value": round(float(ols_sens.pvalues["z_diabetes"]), 4),
        "collinearity_note": "County diabetes, food insecurity, and Medi-Cal share correlate at r=0.92–0.96; primary equity model uses Medi-Cal share directly to prevent collinear sign reversal.",
        "by_star_rating": by_star_list,
        "by_medi_cal_quartile": by_q_list,
        "by_condition": by_cond_list,
        "by_ownership": by_own_list,
    }


def run_model3_ed_and_scenarios(con: duckdb.DuckDBPyConnection, oe_df: pd.DataFrame) -> dict:
    # ED statewide & regional change from 2019 to latest year
    ed = con.execute("SELECT * FROM mart_ed_recovery ORDER BY ca_region, year").df()
    max_yr = int(ed["year"].max())
    ed_sw_19 = ed[(ed["ca_region"] == "STATEWIDE") & (ed["year"] == 2019)].iloc[0]
    ed_sw_now = ed[(ed["ca_region"] == "STATEWIDE") & (ed["year"] == max_yr)].iloc[0]
    ed_sw_20 = ed[(ed["ca_region"] == "STATEWIDE") & (ed["year"] == 2020)].iloc[0]

    ed_regions_now = ed[(ed["ca_region"] != "STATEWIDE") & (ed["year"] == max_yr)].copy()
    regional_ed = [
        {
            "region": str(r["ca_region"]),
            "total_encounters": int(r["ed_total_encounters"]),
            "admitted": int(r["ed_admitted_inpatient"]),
            "admit_conv_pct": round(float(r["admit_conversion_pct"]), 2),
            "encounters_index_2019": round(float(r["encounters_index_2019"]), 1) if pd.notna(r["encounters_index_2019"]) else None,
        }
        for _, r in ed_regions_now.sort_values("encounters_index_2019", ascending=False).iterrows()
    ]

    # Unit cost benchmarks from our actual warehouse tables
    medicare_avg_pmt = float(
        con.execute(
            "SELECT SUM(total_medicare_payments) / SUM(total_discharges) FROM mart_medicare_drg_summary"
        ).fetchone()[0]
    )
    medicare_all_avg_pmt = float(
        con.execute(
            "SELECT SUM(total_all_payments) / SUM(total_discharges) FROM mart_medicare_drg_summary"
        ).fetchone()[0]
    )
    hist_yr = int(con.execute("SELECT MAX(year) FROM mart_payer_financial_gap").fetchone()[0])
    hist_rows = con.execute(
        f"SELECT payer_group, discharge_share_pct, revenue_share_pct, net_rev_per_discharge, share_gap_pp "
        f"FROM mart_payer_financial_gap WHERE year = {hist_yr}"
    ).df()
    medi_cal_hist_rev = float(
        hist_rows.loc[hist_rows["payer_group"] == "Medi-Cal", "net_rev_per_discharge"].iloc[0]
    )
    commercial_hist_rev = float(
        hist_rows.loc[hist_rows["payer_group"] == "Commercial / Private", "net_rev_per_discharge"].iloc[0]
    )
    all_payer_hist_rev = float(
        con.execute(
            f"SELECT SUM(total_net_revenue) / SUM(total_discharges) FROM mart_payer_financial_gap WHERE year = {hist_yr}"
        ).fetchone()[0]
    )

    # Excess preventable hospitalizations above county median PQI-90 risk-adjusted rate
    valid = oe_df.dropna(subset=["pqi_overall_risk_adj_rate", "pqi_overall_count", "adult_population_18plus"]).copy()
    median_rate = float(valid["pqi_overall_risk_adj_rate"].median())
    # County excess rate above median (using observed hospitalizations scaled by risk-adjusted excess share)
    valid["excess_rate_above_median"] = np.maximum(0.0, valid["pqi_overall_risk_adj_rate"] - median_rate)
    valid["excess_share"] = valid["excess_rate_above_median"] / valid["pqi_overall_risk_adj_rate"]
    valid["est_excess_admissions"] = valid["pqi_overall_count"] * valid["excess_share"]
    total_pqi_admissions = float(valid["pqi_overall_count"].sum())
    total_excess_admissions = float(valid["est_excess_admissions"].sum())

    # Conservative benchmark: use Medicare total payment per discharge as transparent current-dollar unit proxy
    unit_cost_conservative = round(all_payer_hist_rev, 0)
    unit_cost_medicare = round(medicare_all_avg_pmt, 0)

    scenarios = []
    for pct in [10, 15, 25, 50]:
        avoided = total_excess_admissions * (pct / 100.0)
        scenarios.append({
            "reduction_pct": pct,
            "avoided_admissions": int(round(avoided)),
            "savings_hist_hcai_m": round(avoided * unit_cost_conservative / 1e6, 1),
            "savings_medicare_proxy_m": round(avoided * unit_cost_medicare / 1e6, 1),
        })

    return {
        "ed_recovery": {
            "latest_year": max_yr,
            "encounters_2019": int(ed_sw_19["ed_total_encounters"]),
            "encounters_2020": int(ed_sw_20["ed_total_encounters"]),
            "encounters_latest": int(ed_sw_now["ed_total_encounters"]),
            "encounters_pct_vs_2019": round(100.0 * (ed_sw_now["ed_total_encounters"] / ed_sw_19["ed_total_encounters"] - 1), 1),
            "admits_2019": int(ed_sw_19["ed_admitted_inpatient"]),
            "admits_latest": int(ed_sw_now["ed_admitted_inpatient"]),
            "admit_conv_2019_pct": round(float(ed_sw_19["admit_conversion_pct"]), 2),
            "admit_conv_2020_pct": round(float(ed_sw_20["admit_conversion_pct"]), 2),
            "admit_conv_latest_pct": round(float(ed_sw_now["admit_conversion_pct"]), 2),
            "regional_latest": regional_ed,
        },
        "payer_gap_summary": {
            "hist_year": hist_yr,
            "medi_cal_net_rev_per_disch": round(medi_cal_hist_rev, 0),
            "commercial_net_rev_per_disch": round(commercial_hist_rev, 0),
            "all_payer_net_rev_per_disch": round(all_payer_hist_rev, 0),
            "commercial_to_medi_cal_ratio": round(commercial_hist_rev / medi_cal_hist_rev, 2),
            "rows": hist_rows.to_dict(orient="records"),
        },
        "cost_scenario": {
            "benchmark_pqi_median_rate": round(median_rate, 1),
            "total_pqi_admissions_modeled": int(round(total_pqi_admissions)),
            "est_excess_admissions_above_median": int(round(total_excess_admissions)),
            "counties_above_median": int((valid["excess_rate_above_median"] > 0).sum()),
            "unit_cost_hcai_2015_all_payer": int(unit_cost_conservative),
            "unit_cost_medicare_total_pmt": int(unit_cost_medicare),
            "unit_cost_medicare_only_pmt": int(round(medicare_avg_pmt, 0)),
            "scenarios": scenarios,
            "note": "Illustrative benchmark scenarios only; not causal forecasts. Excess admissions apply each county's risk-adjusted rate gap above the California county median to reported PQI-90 hospitalizations.",
        },
    }


def main() -> int:
    con = duckdb.connect(str(DB_PATH))

    print("[model 1] Fitting County Risk-Adjusted PQI O/E model (OLS-HC3 + WLS/log sensitivity) ...")
    oe_df, m1_summary = run_model1_county_oe(con)
    con.register("oe_df_tmp", oe_df)
    con.execute("CREATE OR REPLACE TABLE model_county_oe AS SELECT * FROM oe_df_tmp")
    con.unregister("oe_df_tmp")

    print(f"  n={m1_summary['n_counties_modeled']} counties | R2={m1_summary['r_squared']} (WLS={m1_summary['wls_r_squared']}, log={m1_summary['log_ols_r_squared']})")
    print(f"  Spearman(Raw rank, O/E rank) = {m1_summary['raw_vs_oe_spearman_rho']}")
    print(f"  Elevated (O/E>=1.15): {m1_summary['elevated_count']} | Outperforming (O/E<=0.85): {m1_summary['outperforming_count']}")
    for c in m1_summary["coefficients"]:
        print(f"    {c['label']:36s} coef={c['coef']:+7.2f}  CI=[{c['ci_low']:+.2f}, {c['ci_high']:+.2f}]  p={c['p_value']:.4f}  VIF={c['vif']}")

    print("\n[model 2] Fitting CMS HRRP Readmission & Safety-Net Equity models (hospital-clustered) ...")
    m2_summary = run_model2_hrrp_equity(con)
    print(f"  n={m2_summary['n_hospital_condition_rows']} hospital-condition rows across {m2_summary['n_unique_hospitals']} CA hospitals")
    print(f"  Penalized (ERR>1.0): {m2_summary['overall_penalized_pct']}% of measures | {m2_summary['pct_hospitals_any_penalty']}% of hospitals w/ >=1 penalty")
    for c in m2_summary["ols_coefficients"]:
        print(f"    OLS   {c['label']:38s} coef={c['coef']:+.4f}  p={c['p_value']:.4f}")
    for c in m2_summary["logit_odds_ratios"]:
        print(f"    Logit {c['label']:38s} OR={c['odds_ratio']:.2f}  CI=[{c['ci_low']:.2f}, {c['ci_high']:.2f}]  p={c['p_value']:.4f}")

    print("\n[model 3] Summarizing ED post-pandemic recovery, payer gap & policy cost scenarios ...")
    m3_summary = run_model3_ed_and_scenarios(con, oe_df)
    ed = m3_summary["ed_recovery"]
    print(f"  ED Encounters 2019={ed['encounters_2019']:,} -> {ed['latest_year']}={ed['encounters_latest']:,} ({ed['encounters_pct_vs_2019']:+.1f}%)")
    print(f"  ED Admit Conversion: 2019={ed['admit_conv_2019_pct']}% -> 2020={ed['admit_conv_2020_pct']}% -> {ed['latest_year']}={ed['admit_conv_latest_pct']}%")
    pg = m3_summary["payer_gap_summary"]
    print(f"  Historical ({pg['hist_year']}) Commercial/Medi-Cal net rev per discharge ratio: {pg['commercial_to_medi_cal_ratio']}x (${pg['commercial_net_rev_per_disch']:,.0f} vs ${pg['medi_cal_net_rev_per_disch']:,.0f})")
    cs = m3_summary["cost_scenario"]
    print(f"  Excess PQI admissions above median ({cs['benchmark_pqi_median_rate']}/100k): {cs['est_excess_admissions_above_median']:,} across {cs['counties_above_median']} counties")
    for s in cs["scenarios"]:
        print(f"    {s['reduction_pct']:2d}% reduction -> {s['avoided_admissions']:,} avoided admissions | ${s['savings_hist_hcai_m']}M (HCAI rev) / ${s['savings_medicare_proxy_m']}M (Medicare pmt)")

    # Save enriched county_overview with O/E to Tableau exports too
    con.execute(f"COPY model_county_oe TO '{ROOT / 'exports' / 'tableau' / 'county_overview_with_oe.csv'}' (HEADER, DELIMITER ',')")
    con.close()

    results = {
        "model1_county_oe": m1_summary,
        "model2_hrrp_equity": m2_summary,
        "model3_ed_and_scenarios": m3_summary,
    }
    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved -> {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
