#!/usr/bin/env python3
"""Upgraded v2 biostatistics, equity, longitudinal, and ROI modeling suite.

Models:
  1A. 2024 County Risk-Adjusted PQI-90 O/E + Provider Supply + Empirical Bayes Shrinkage
      - HC3 OLS + WLS + log-rate + large-county sensitivity checks
      - Method-of-moments Empirical Bayes shrinkage on log(O/E) to prevent small-county noise
      - Funnel plot 95% and 99.8% control limits as a function of adult population
  1B. 2016-2024 Longitudinal Panel Mixed-Effects & Difference-in-Differences (DiD)
      - Random-intercept MixedLM across 9 ICD-10 years (~504 county-years)
      - DiD comparing high vs. low Medi-Cal counties across Pre-COVID, Continuous Enrollment, and Unwinding
  2. Hospital-Level CMS HRRP Safety-Net Equity & 2024 Financial Margin Model
      - Uses each hospital's OWN 2024 HCAI Medi-Cal discharge share (via official 100% matched crosswalk)
      - Hospital-clustered OLS & Logistic Regression + SF dual-hospital spotlight (UCSF vs. ZSFG)
  3. 2024 Payer Financial Gap, 2012-2025 Medi-Cal Trend & 7-Scope Net-ROI Simulator Data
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


def run_model1a_county_oe_eb(con: duckdb.DuckDBPyConnection) -> tuple[pd.DataFrame, dict]:
    df = con.execute("SELECT * FROM mart_county_overview ORDER BY county_name").df()
    model_cols = [
        "pqi_overall_risk_adj_rate",
        "pqi_overall_count",
        "medi_cal_share_pct",
        "diabetes_pct",
        "uninsured_pct",
        "food_insecurity_pct",
        "housing_insecurity_pct",
        "physician_per_100k",
        "adult_population_18plus",
    ]
    sub = df.dropna(subset=model_cols).copy()
    sub = sub[sub["pqi_overall_risk_adj_rate"] > 0].copy()

    # Composite SDOH & Chronic Burden Index (avoids r>0.90 collinearity)
    sdoh_components = ["diabetes_pct", "uninsured_pct", "food_insecurity_pct", "housing_insecurity_pct"]
    for col in sdoh_components:
        mu, sd = float(sub[col].mean()), float(sub[col].std(ddof=1))
        sub[f"z_{col}"] = (sub[col] - mu) / sd
    sub["sdoh_chronic_index"] = sub[[f"z_{col}" for col in sdoh_components]].mean(axis=1)
    sub["phys_per_100_scaled"] = sub["physician_per_100k"] / 100.0

    # Primary model: Medi-Cal share + SDOH index + Physician supply (per +100/100k)
    predictors = ["medi_cal_share_pct", "sdoh_chronic_index", "phys_per_100_scaled"]
    X = sm.add_constant(sub[predictors])
    y = sub["pqi_overall_risk_adj_rate"]
    ols = sm.OLS(y, X).fit(cov_type="HC3")

    vifs = {col: round(float(variance_inflation_factor(X.values, i + 1)), 2) for i, col in enumerate(predictors)}

    # Uncollapsed diagnostic for transparency
    full_cols = ["medi_cal_share_pct", "diabetes_pct", "uninsured_pct", "food_insecurity_pct"]
    X_full = sm.add_constant(sub[full_cols])
    max_vif_full = round(max(float(variance_inflation_factor(X_full.values, i + 1)) for i in range(len(full_cols))), 2)

    # Sensitivity checks
    wls = sm.WLS(y, X, weights=np.sqrt(sub["adult_population_18plus"])).fit(cov_type="HC3")
    ols_log = sm.OLS(np.log(y), X).fit(cov_type="HC3")
    big = sub[sub["adult_population_18plus"] >= 50000].copy()
    ols_big = sm.OLS(big["pqi_overall_risk_adj_rate"], sm.add_constant(big[predictors])).fit(cov_type="HC3")

    # Raw O/E
    sub["expected_pqi_rate"] = np.clip(ols.predict(X), a_min=50.0, a_max=None)
    sub["pqi_oe_ratio"] = sub["pqi_overall_risk_adj_rate"] / sub["expected_pqi_rate"]
    sub["pqi_residual"] = sub["pqi_overall_risk_adj_rate"] - sub["expected_pqi_rate"]
    resid_sd = float(sub["pqi_residual"].std(ddof=1))
    sub["pqi_residual_z"] = sub["pqi_residual"] / resid_sd if resid_sd > 0 else 0.0

    # Empirical Bayes Shrinkage on log(O/E) scale (accounts for county population precision)
    # Expected count proxy using modeled expected rate * adult_population / 100k
    exp_events = np.clip(sub["expected_pqi_rate"] * sub["adult_population_18plus"] / 100000.0, a_min=5.0, a_max=None)
    sub["expected_pqi_events"] = exp_events
    log_oe = np.log(sub["pqi_oe_ratio"])
    # Poisson sampling variance of log(O/E) ~= 1 / E; inflate slightly for overdispersion in rate adjustment
    samp_var = 1.0 / exp_events
    total_var = float(np.var(log_oe, ddof=1))
    tau2 = max(0.005, total_var - float(np.mean(samp_var)))
    # Note: use mild dispersion floor (samp_var * 8) so tiny rural counties (<25k adults) visibly shrink responsibly
    eff_samp_var = samp_var * 8.0
    sub["eb_weight"] = np.clip(tau2 / (tau2 + eff_samp_var), 0.15, 0.995)
    sub["eb_oe_ratio"] = np.exp(sub["eb_weight"] * log_oe)
    sub["eb_shrinkage_pct"] = (1.0 - sub["eb_weight"]) * 100.0

    # Funnel plot exact control limits around O/E = 1.0 (using overdispersion-scaled Poisson SE)
    se_funnel = np.sqrt(eff_samp_var)
    sub["funnel_95_low"] = np.maximum(0.25, 1.0 - 1.96 * se_funnel)
    sub["funnel_95_high"] = 1.0 + 1.96 * se_funnel
    sub["funnel_998_low"] = np.maximum(0.20, 1.0 - 3.09 * se_funnel)
    sub["funnel_998_high"] = 1.0 + 3.09 * se_funnel

    sub["raw_rank_worst"] = sub["pqi_overall_risk_adj_rate"].rank(ascending=False, method="min").astype(int)
    sub["oe_rank_worst"] = sub["eb_oe_ratio"].rank(ascending=False, method="min").astype(int)
    sub["rank_shift_raw_to_oe"] = sub["raw_rank_worst"] - sub["oe_rank_worst"]

    def classify_oe(oe: float) -> str:
        if oe >= 1.15:
            return "Elevated Above Expected"
        if oe <= 0.85:
            return "Outperforming Expectations"
        return "In Line with Peers"

    sub["oe_status"] = sub["eb_oe_ratio"].apply(classify_oe)

    # Merge back onto all 58 counties
    oe_cols = [
        "county_name", "sdoh_chronic_index", "expected_pqi_rate",
        "pqi_oe_ratio", "eb_oe_ratio", "eb_weight", "eb_shrinkage_pct",
        "pqi_residual", "pqi_residual_z", "expected_pqi_events",
        "funnel_95_low", "funnel_95_high", "funnel_998_low", "funnel_998_high",
        "raw_rank_worst", "oe_rank_worst", "rank_shift_raw_to_oe", "oe_status",
    ]
    out_df = df.merge(sub[oe_cols], on="county_name", how="left")
    out_df["oe_status"] = out_df["oe_status"].fillna("Suppressed / Small Sample")

    label_map = {
        "const": "Intercept",
        "medi_cal_share_pct": "Medi-Cal Discharge Share (+1 pp)",
        "sdoh_chronic_index": "SDOH & Chronic Burden Index (+1 SD)",
        "phys_per_100_scaled": "Physicians per 100k (+100)",
    }
    ci = ols.conf_int()
    coef_rows = [
        {
            "term": t,
            "label": label_map.get(t, t),
            "coef": round(float(ols.params[t]), 2),
            "se_hc3": round(float(ols.bse[t]), 2),
            "ci_low": round(float(ci.loc[t, 0]), 2),
            "ci_high": round(float(ci.loc[t, 1]), 2),
            "p_value": round(float(ols.pvalues[t]), 4),
            "vif": vifs.get(t),
        }
        for t in X.columns
    ]

    # Small vs large county shrinkage examples
    shrink_examples = (
        sub.sort_values("eb_shrinkage_pct", ascending=False)
        .head(4)[["county_name", "adult_population_18plus", "pqi_oe_ratio", "eb_oe_ratio", "eb_shrinkage_pct"]]
        .to_dict(orient="records")
    )

    # Check physician supply correlation with O/E
    phys_corr_oe = float(sub["physician_per_100k"].corr(sub["eb_oe_ratio"]))
    ret_sub = sub.dropna(subset=["phys_retiring_5yr_pct"])
    ret_corr_oe = float(ret_sub["phys_retiring_5yr_pct"].corr(ret_sub["eb_oe_ratio"])) if len(ret_sub) > 10 else None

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
        "eb_tau2": round(float(tau2), 4),
        "median_pqi_risk_adj_rate": round(float(sub["pqi_overall_risk_adj_rate"].median()), 1),
        "elevated_count": int((sub["oe_status"] == "Elevated Above Expected").sum()),
        "outperforming_count": int((sub["oe_status"] == "Outperforming Expectations").sum()),
        "phys_supply_corr_with_oe": round(phys_corr_oe, 3),
        "phys_retirement_corr_with_oe": round(ret_corr_oe, 3) if ret_corr_oe is not None else None,
        "coefficients": coef_rows,
        "sensitivity": {
            "max_vif_collapsed_model": max(vifs.values()),
            "max_vif_uncollapsed_4var": max_vif_full,
            "wls_medi_cal_coef": round(float(wls.params["medi_cal_share_pct"]), 2),
            "wls_phys_coef": round(float(wls.params["phys_per_100_scaled"]), 2),
        },
        "shrinkage_examples": shrink_examples,
        "biggest_elevated_oe": (
            sub.sort_values("eb_oe_ratio", ascending=False)
            .head(5)[["county_name", "pqi_overall_risk_adj_rate", "expected_pqi_rate", "pqi_oe_ratio", "eb_oe_ratio", "physician_per_100k", "medi_cal_share_pct"]]
            .to_dict(orient="records")
        ),
        "top_outperformers_oe": (
            sub.sort_values("eb_oe_ratio", ascending=True)
            .head(5)[["county_name", "pqi_overall_risk_adj_rate", "expected_pqi_rate", "pqi_oe_ratio", "eb_oe_ratio", "physician_per_100k", "medi_cal_share_pct"]]
            .to_dict(orient="records")
        ),
    }
    return out_df, summary


def run_model1b_longitudinal_did(con: duckdb.DuckDBPyConnection) -> dict:
    panel = con.execute("SELECT * FROM mart_pqi_panel_2016_2024").df()
    sub = panel.dropna(subset=["risk_adj_rate_per_100k", "medi_cal_share_pct"]).copy()
    sub = sub[sub["risk_adj_rate_per_100k"] > 0].copy()

    # Define treatment group strictly from PRE-COVID baseline (2016-2019 avg Medi-Cal share >= median)
    pre_mc = (
        sub[sub["year"].between(2016, 2019)]
        .groupby("county_name")["medi_cal_share_pct"]
        .mean()
    )
    med_mc = float(pre_mc.median())
    high_mc_counties = set(pre_mc[pre_mc >= med_mc].index)
    sub["high_medi_cal_pre"] = sub["county_name"].isin(high_mc_counties).astype(int)
    sub["period_short"] = sub["policy_period"].map({
        "Pre-COVID (2016-2019)": "1_PreCOVID",
        "Continuous Enrollment (2020-2022)": "2_ContEnroll",
        "Unwinding (2023-2024)": "3_Unwinding",
    })

    # Random-intercept linear mixed-effects model (within- & between-county longitudinal trends)
    mlm = smf.mixedlm(
        "risk_adj_rate_per_100k ~ medi_cal_share_pct + C(period_short, Treatment('1_PreCOVID'))",
        data=sub,
        groups=sub["county_name"],
    ).fit(reml=True)

    # County-clustered Difference-in-Differences with explicit interaction columns (guaranteed full-rank)
    sub["is_cont"] = (sub["period_short"] == "2_ContEnroll").astype(int)
    sub["is_unwind"] = (sub["period_short"] == "3_Unwinding").astype(int)
    sub["did_cont"] = sub["high_medi_cal_pre"] * sub["is_cont"]
    sub["did_unwind"] = sub["high_medi_cal_pre"] * sub["is_unwind"]
    did = smf.ols(
        "risk_adj_rate_per_100k ~ is_cont + is_unwind + did_cont + did_unwind + C(county_name)",
        data=sub,
    ).fit(cov_type="cluster", cov_kwds={"groups": sub["county_name"]})

    # Compute clean group means by year for trend plotting
    yr_means = (
        sub.groupby(["year", "high_medi_cal_pre"])["risk_adj_rate_per_100k"]
        .mean()
        .unstack()
        .reset_index()
    )
    yr_means.columns = ["year", "low_mc_avg", "high_mc_avg"]

    def term_info(res, term, label):
        ci = res.conf_int()
        return {
            "term": term,
            "label": label,
            "coef": round(float(res.params[term]), 1),
            "ci_low": round(float(ci.loc[term, 0]), 1),
            "ci_high": round(float(ci.loc[term, 1]), 1),
            "p_value": round(float(res.pvalues[term]), 4),
        }

    return {
        "n_county_years": int(len(sub)),
        "n_counties": int(sub["county_name"].nunique()),
        "pre_covid_medi_cal_median_pct": round(med_mc, 1),
        "mixedlm_estimates": [
            term_info(mlm, "medi_cal_share_pct", "Medi-Cal Share (+1 pp)"),
            term_info(mlm, "C(period_short, Treatment('1_PreCOVID'))[T.2_ContEnroll]", "Continuous Enrollment (2020–22) vs. Pre-COVID"),
            term_info(mlm, "C(period_short, Treatment('1_PreCOVID'))[T.3_Unwinding]", "Unwinding (2023–24) vs. Pre-COVID"),
        ],
        "did_interactions": [
            term_info(did, "did_cont", "High Medi-Cal × 2020–22 (DiD)"),
            term_info(did, "did_unwind", "High Medi-Cal × 2023–24 Unwinding (DiD)"),
        ],
        "yearly_group_means": [
            {"year": int(r["year"]), "low_mc_avg": round(float(r["low_mc_avg"]), 1), "high_mc_avg": round(float(r["high_mc_avg"]), 1)}
            for _, r in yr_means.iterrows()
        ],
    }


def run_model2_hrrp_hospital_level(con: duckdb.DuckDBPyConnection) -> dict:
    df = con.execute("SELECT * FROM mart_hospital_hrrp_equity").df()
    sub = df.dropna(subset=["excess_readmission_ratio", "ownership_group", "condition_label", "hosp_medi_cal_share_2024"]).copy()
    sub["is_penalized_int"] = (sub["excess_readmission_ratio"] > 1.0).astype(int)
    sub["hosp_mc_per10pp"] = sub["hosp_medi_cal_share_2024"] / 10.0

    # Hospital-level clustered OLS & Logistic Regression using ACTUAL hospital 2024 Medi-Cal share!
    ols = smf.ols(
        "excess_readmission_ratio ~ hosp_mc_per10pp + C(ownership_group, Treatment('Non-Profit')) + C(condition_label)",
        data=sub,
    ).fit(cov_type="cluster", cov_kwds={"groups": sub["ccn"]})

    logit = smf.logit(
        "is_penalized_int ~ hosp_mc_per10pp + C(ownership_group, Treatment('Non-Profit')) + C(condition_label)",
        data=sub,
    ).fit(disp=False, cov_type="cluster", cov_kwds={"groups": sub["ccn"]})

    label_map = {
        "Intercept": "Intercept (Non-Profit, Heart Attack)",
        "hosp_mc_per10pp": "Hospital's Own Medi-Cal Share (+10 pp, 2024)",
        "C(ownership_group, Treatment('Non-Profit'))[T.For-Profit]": "For-Profit vs. Non-Profit",
        "C(ownership_group, Treatment('Non-Profit'))[T.Government / Public]": "Government/Public vs. Non-Profit",
    }

    ci_ols = ols.conf_int()
    ols_rows = [
        {
            "term": t, "label": label_map[t],
            "coef": round(float(ols.params[t]), 4),
            "ci_low": round(float(ci_ols.loc[t, 0]), 4),
            "ci_high": round(float(ci_ols.loc[t, 1]), 4),
            "p_value": round(float(ols.pvalues[t]), 4),
        }
        for t in label_map if t in ols.params.index
    ]

    ci_logit = logit.conf_int()
    logit_rows = [
        {
            "term": t, "label": label_map[t],
            "odds_ratio": round(float(np.exp(logit.params[t])), 2),
            "ci_low": round(float(np.exp(ci_logit.loc[t, 0])), 2),
            "ci_high": round(float(np.exp(ci_logit.loc[t, 1])), 2),
            "p_value": round(float(logit.pvalues[t]), 4),
        }
        for t in ["hosp_mc_per10pp", "C(ownership_group, Treatment('Non-Profit'))[T.For-Profit]", "C(ownership_group, Treatment('Non-Profit'))[T.Government / Public]"]
        if t in logit.params.index
    ]

    # Hospital-level Medi-Cal quartiles (with 2024 operating margin!)
    hosp_lvl = (
        sub.groupby("ccn")
        .agg(
            facility_name=("facility_name", "first"),
            county_name=("county_name", "first"),
            hosp_mc=("hosp_medi_cal_share_2024", "first"),
            hosp_op_margin=("hosp_op_margin_2024", "first"),
            mean_err=("excess_readmission_ratio", "mean"),
            any_penalty=("is_penalized_int", "max"),
            pct_penalized=("is_penalized_int", "mean"),
        )
        .reset_index()
    )
    hosp_lvl["mc_quartile"] = pd.qcut(
        hosp_lvl["hosp_mc"], 4,
        labels=["Q1 Lowest Medi-Cal", "Q2 Low-Mid", "Q3 High-Mid", "Q4 Highest Medi-Cal"],
    )
    by_q = (
        hosp_lvl.groupby("mc_quartile", observed=False)
        .agg(
            hospitals=("ccn", "count"),
            min_mc=("hosp_mc", "min"),
            max_mc=("hosp_mc", "max"),
            mean_err=("mean_err", "mean"),
            median_op_margin=("hosp_op_margin", "median"),
            pct_measures_penalized=("pct_penalized", lambda s: 100.0 * s.mean()),
            pct_hospitals_any_penalty=("any_penalty", lambda s: 100.0 * s.mean()),
        )
        .reset_index()
    )
    by_q_list = [
        {
            "quartile": str(r["mc_quartile"]),
            "hospitals": int(r["hospitals"]),
            "mc_range": f"{r['min_mc']:.1f}%–{r['max_mc']:.1f}%",
            "mean_err": round(float(r["mean_err"]), 3),
            "median_op_margin_pct": round(float(r["median_op_margin"]), 1) if pd.notna(r["median_op_margin"]) else None,
            "pct_measures_penalized": round(float(r["pct_measures_penalized"]), 1),
            "pct_hospitals_any_penalty": round(float(r["pct_hospitals_any_penalty"]), 1),
        }
        for _, r in by_q.iterrows()
    ]

    # By ownership
    by_own = (
        sub.groupby("ownership_group")
        .agg(
            hospitals=("ccn", "nunique"),
            measures=("excess_readmission_ratio", "count"),
            mean_err=("excess_readmission_ratio", "mean"),
            penalized_pct=("is_penalized_int", lambda s: 100.0 * s.mean()),
            avg_hosp_medi_cal=("hosp_medi_cal_share_2024", "mean"),
            median_op_margin=("hosp_op_margin_2024", "median"),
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
            "avg_hosp_medi_cal": round(float(r["avg_hosp_medi_cal"]), 1),
            "median_op_margin_pct": round(float(r["median_op_margin"]), 1) if pd.notna(r["median_op_margin"]) else None,
        }
        for _, r in by_own.iterrows()
    ]

    # Same-county SF spotlight: UCSF Medical Center (050454) vs Zuckerberg SF General (050228)
    sf_rows = con.execute("""
        SELECT
            ccn, facility_name, ownership_group, star_rating,
            MAX(staffed_beds) AS staffed_beds,
            MAX(hosp_discharges_2024) AS discharges_2024,
            MAX(hosp_medi_cal_share_2024) AS medi_cal_share_2024,
            MAX(hosp_op_margin_2024) AS op_margin_2024,
            MAX(hosp_net_ops_2024) AS net_ops_2024,
            ROUND(AVG(excess_readmission_ratio), 3) AS avg_hrrp_err,
            COUNT(*) FILTER (WHERE is_penalized_err) AS penalized_measures,
            COUNT(*) FILTER (WHERE excess_readmission_ratio IS NOT NULL) AS evaluated_measures
        FROM mart_hospital_hrrp_equity
        WHERE ccn IN ('050454', '050228')
        GROUP BY ccn, facility_name, ownership_group, star_rating
        ORDER BY ccn DESC
    """).df()
    sf_spotlight = [
        {
            "ccn": str(r["ccn"]),
            "facility_name": str(r["facility_name"]),
            "ownership_group": str(r["ownership_group"]),
            "star_rating": int(r["star_rating"]) if pd.notna(r["star_rating"]) else None,
            "staffed_beds": int(r["staffed_beds"]) if pd.notna(r["staffed_beds"]) else None,
            "discharges_2024": int(r["discharges_2024"]) if pd.notna(r["discharges_2024"]) else None,
            "medi_cal_share_2024": round(float(r["medi_cal_share_2024"]), 1) if pd.notna(r["medi_cal_share_2024"]) else None,
            "op_margin_2024": round(float(r["op_margin_2024"]), 1) if pd.notna(r["op_margin_2024"]) else None,
            "net_ops_m": round(float(r["net_ops_2024"]) / 1e6, 1) if pd.notna(r["net_ops_2024"]) else None,
            "avg_hrrp_err": float(r["avg_hrrp_err"]) if pd.notna(r["avg_hrrp_err"]) else None,
            "penalized_measures": int(r["penalized_measures"]),
            "evaluated_measures": int(r["evaluated_measures"]),
        }
        for _, r in sf_rows.iterrows()
    ]

    # Also overall HRRP count (including Kaiser/unmatched financial) for consistent headline KPI
    all_valid = df.dropna(subset=["excess_readmission_ratio"]).copy()
    all_hosp_any = all_valid.groupby("ccn")["is_penalized_err"].max().mean() * 100.0

    # 2024 Operating Margin across ALL comparable acute hospitals (for clean Tab 3 summary)
    fin24 = con.execute("SELECT medi_cal_disch_share_pct, operating_margin_pct FROM fact_hospital_financial_2024 WHERE dis_total > 0 AND operating_margin_pct BETWEEN -100 AND 100").df()
    fin24["mc_q"] = pd.qcut(fin24["medi_cal_disch_share_pct"], 4, labels=["Q1 Lowest", "Q2 Low-Mid", "Q3 High-Mid", "Q4 Highest"])
    margin_by_q = [
        {
            "quartile": str(k),
            "median_margin_pct": round(float(g["operating_margin_pct"].median()), 1),
            "pct_negative_margin": round(100.0 * float((g["operating_margin_pct"] < 0).mean()), 1),
            "hospitals": int(len(g)),
        }
        for k, g in fin24.groupby("mc_q", observed=False)
    ]

    return {
        "n_hospital_condition_rows": int(len(sub)),
        "n_unique_hospitals": int(sub["ccn"].nunique()),
        "n_total_hrrp_measures_all": int(len(all_valid)),
        "n_total_hrrp_hospitals_all": int(all_valid["ccn"].nunique()),
        "overall_penalized_pct": round(100.0 * float(sub["is_penalized_int"].mean()), 1),
        "pct_hospitals_any_penalty": round(float(all_hosp_any), 1),
        "pct_modeled_hospitals_any_penalty": round(100.0 * float(hosp_lvl["any_penalty"].mean()), 1),
        "ols_r_squared": round(float(ols.rsquared), 3),
        "ols_coefficients": ols_rows,
        "logit_odds_ratios": logit_rows,
        "by_medi_cal_quartile": by_q_list,
        "by_ownership": by_own_list,
        "margin_by_mc_quartile_all_2024": margin_by_q,
        "sf_dual_hospital_spotlight": sf_spotlight,
    }


def run_model3_financials_ed_and_scopes(con: duckdb.DuckDBPyConnection, oe_df: pd.DataFrame) -> dict:
    # ED recovery
    ed = con.execute("SELECT * FROM mart_ed_recovery ORDER BY ca_region, year").df()
    max_yr = int(ed["year"].max())
    ed_sw_19 = ed[(ed["ca_region"] == "STATEWIDE") & (ed["year"] == 2019)].iloc[0]
    ed_sw_20 = ed[(ed["ca_region"] == "STATEWIDE") & (ed["year"] == 2020)].iloc[0]
    ed_sw_now = ed[(ed["ca_region"] == "STATEWIDE") & (ed["year"] == max_yr)].iloc[0]

    # 2024 Comparable Hospital Payer Financial Gap (current!)
    p24 = con.execute("SELECT * FROM mart_payer_financial_gap_2024").df()
    mc24 = float(p24.loc[p24["payer_group"] == "Medi-Cal", "net_rev_per_discharge_all_care"].iloc[0])
    com24 = float(p24.loc[p24["payer_group"] == "Commercial / Private", "net_rev_per_discharge_all_care"].iloc[0])
    all24_rev_per_disch = float(p24["total_net_revenue"].sum() / p24["total_discharges"].sum())
    pub24_dis = float(p24.loc[p24["payer_group"].isin(["Medi-Cal", "Medicare"]), "discharge_share_pct"].sum())
    pub24_rev = float(p24.loc[p24["payer_group"].isin(["Medi-Cal", "Medicare"]), "revenue_share_pct"].sum())

    # Medicare MS-DRG unit payment proxy
    medicare_all_avg_pmt = float(con.execute("SELECT SUM(total_all_payments) / SUM(total_discharges) FROM mart_medicare_drg_summary").fetchone()[0])

    # Historical 2015 inpatient-only reference
    p15 = con.execute("SELECT payer_group, discharge_share_pct, revenue_share_pct, net_rev_per_discharge FROM mart_payer_financial_gap WHERE year = 2015").df()
    mc15 = float(p15.loc[p15["payer_group"] == "Medi-Cal", "net_rev_per_discharge"].iloc[0])
    com15 = float(p15.loc[p15["payer_group"] == "Commercial / Private", "net_rev_per_discharge"].iloc[0])

    # Excess preventable admissions across 7 selectable scopes (for Net-ROI simulator!)
    valid = oe_df.dropna(subset=["pqi_overall_risk_adj_rate", "pqi_overall_count"]).copy()
    median_rate = float(valid["pqi_overall_risk_adj_rate"].median())
    valid["excess_rate"] = np.maximum(0.0, valid["pqi_overall_risk_adj_rate"] - median_rate)
    valid["excess_admissions"] = valid["pqi_overall_count"] * (valid["excess_rate"] / valid["pqi_overall_risk_adj_rate"])

    def scope_stats(key, label_en, label_zh, mask):
        sub_s = valid[mask]
        return {
            "key": key,
            "label_en": label_en,
            "label_zh": label_zh,
            "counties": int((sub_s["excess_rate"] > 0).sum()),
            "total_pqi_admissions": int(round(float(sub_s["pqi_overall_count"].sum()))),
            "excess_admissions": int(round(float(sub_s["excess_admissions"].sum()))),
        }

    scopes = [
        scope_stats("all_above_median", "All 28 Counties Above Median", "全部高于中位数的 28 县", valid["excess_rate"] > 0),
        scope_stats("eb_outliers", "Only EB O/E ≥ 1.15 Outliers", "仅 EB O/E ≥ 1.15 异常高值县", valid["eb_oe_ratio"] >= 1.15),
        scope_stats("central_valley", "Central Valley", "中央谷地 (Central Valley)", valid["ca_region"] == "Central Valley"),
        scope_stats("southern_ca", "Southern California", "南加州 (Southern California)", valid["ca_region"] == "Southern California"),
        scope_stats("sacramento", "Sacramento Metro", "萨克拉门托都会区", valid["ca_region"] == "Sacramento Metro"),
        scope_stats("northern_sierra", "Northern & Sierra", "北加州及内华达山脉", valid["ca_region"] == "Northern & Sierra"),
        scope_stats("bay_area", "Bay Area", "旧金山湾区 (Bay Area)", valid["ca_region"] == "Bay Area"),
    ]

    total_excess = int(round(float(valid["excess_admissions"].sum())))
    scenarios = [
        {
            "reduction_pct": pct,
            "avoided_admissions": int(round(total_excess * pct / 100.0)),
            "savings_medicare_proxy_m": round(total_excess * pct / 100.0 * medicare_all_avg_pmt / 1e6, 1),
            "savings_hcai_2015_inpt_m": round(total_excess * pct / 100.0 * 30699 / 1e6, 1),
        }
        for pct in [10, 15, 25, 50]
    ]

    return {
        "ed_recovery": {
            "latest_year": max_yr,
            "encounters_2019": int(ed_sw_19["ed_total_encounters"]),
            "encounters_2020": int(ed_sw_20["ed_total_encounters"]),
            "encounters_latest": int(ed_sw_now["ed_total_encounters"]),
            "encounters_pct_vs_2019": round(100.0 * (ed_sw_now["ed_total_encounters"] / ed_sw_19["ed_total_encounters"] - 1), 1),
            "admit_conv_2019_pct": round(float(ed_sw_19["admit_conversion_pct"]), 2),
            "admit_conv_2020_pct": round(float(ed_sw_20["admit_conversion_pct"]), 2),
            "admit_conv_latest_pct": round(float(ed_sw_now["admit_conversion_pct"]), 2),
        },
        "payer_gap_2024": {
            "year": 2024,
            "hospital_count": int(p24["hospital_count"].max()),
            "public_discharge_share_pct": round(pub24_dis, 1),
            "public_revenue_share_pct": round(pub24_rev, 1),
            "medi_cal_net_rev_per_disch": round(mc24, 0),
            "commercial_net_rev_per_disch": round(com24, 0),
            "all_payer_net_rev_per_disch": round(all24_rev_per_disch, 0),
            "commercial_to_medi_cal_ratio": round(com24 / mc24, 2),
            "note": "HADR 2024 NETRV_* reflects combined inpatient + outpatient net patient revenue by payer divided by payer discharges.",
            "rows": p24.to_dict(orient="records"),
        },
        "payer_gap_2015_hist": {
            "year": 2015,
            "medi_cal_net_rev_per_disch": round(mc15, 0),
            "commercial_net_rev_per_disch": round(com15, 0),
            "commercial_to_medi_cal_ratio": round(com15 / mc15, 2),
        },
        "cost_scenario": {
            "benchmark_pqi_median_rate": round(median_rate, 1),
            "est_excess_admissions_above_median": total_excess,
            "counties_above_median": int((valid["excess_rate"] > 0).sum()),
            "unit_cost_medicare_total_pmt": int(round(medicare_all_avg_pmt, 0)),
            "unit_cost_hcai_2015_inpt": 30699,
            "default_program_cost_per_case": 2500,
            "scopes": scopes,
            "scenarios": scenarios,
        },
    }


def main() -> int:
    con = duckdb.connect(str(DB_PATH))
    print("[1A] County O/E + Physician Supply + Empirical Bayes Shrinkage + Funnel Limits ...")
    oe_df, m1a = run_model1a_county_oe_eb(con)
    con.register("oe_tmp", oe_df)
    con.execute("CREATE OR REPLACE TABLE model_county_oe AS SELECT * FROM oe_tmp")
    con.unregister("oe_tmp")
    print(f"  n={m1a['n_counties_modeled']} | R2={m1a['r_squared']} (WLS={m1a['wls_r_squared']}) | max VIF={m1a['sensitivity']['max_vif_collapsed_model']}")
    print(f"  Elevated (EB O/E>=1.15): {m1a['elevated_count']} | Outperforming (EB O/E<=0.85): {m1a['outperforming_count']}")
    print(f"  Corr(physicians/100k, EB O/E) = {m1a['phys_supply_corr_with_oe']} | Corr(retiring 5yr%, EB O/E) = {m1a['phys_retirement_corr_with_oe']}")

    print("\n[1B] Longitudinal Panel 2016-2024 Mixed-Effects & DiD ...")
    m1b = run_model1b_longitudinal_did(con)
    print(f"  n={m1b['n_county_years']} county-years across {m1b['n_counties']} counties")
    for row in m1b["mixedlm_estimates"] + m1b["did_interactions"]:
        print(f"    {row['label']:52s} coef={row['coef']:+6.1f}  p={row['p_value']:.4f}")

    print("\n[2] Hospital-Level HRRP Equity Model (using ACTUAL 2024 HCAI Medi-Cal Share!) ...")
    m2 = run_model2_hrrp_hospital_level(con)
    print(f"  n={m2['n_hospital_condition_rows']} measures across {m2['n_unique_hospitals']} matched acute hospitals (all HRRP: {m2['pct_hospitals_any_penalty']}% w/ >=1 penalty)")
    for row in m2["logit_odds_ratios"]:
        print(f"    Logit {row['label']:46s} OR={row['odds_ratio']:.2f} CI=[{row['ci_low']:.2f},{row['ci_high']:.2f}] p={row['p_value']:.4f}")
    print("  2024 Hospital Margin by Medi-Cal Quartile:", m2["margin_by_mc_quartile_all_2024"])
    print("  SF Dual-Hospital Spotlight:", m2["sf_dual_hospital_spotlight"])

    print("\n[3] 2024 Payer Gap, ED Recovery & 7-Scope Net-ROI Scenarios ...")
    m3 = run_model3_financials_ed_and_scopes(con, oe_df)
    p24 = m3["payer_gap_2024"]
    print(f"  2024 ({p24['hospital_count']} hosp): Public={p24['public_discharge_share_pct']}% disch / {p24['public_revenue_share_pct']}% net rev | Commercial/Medi-Cal={p24['commercial_to_medi_cal_ratio']}x (${p24['commercial_net_rev_per_disch']:,.0f} vs ${p24['medi_cal_net_rev_per_disch']:,.0f} total net rev/disch)")
    print("  Top simulator scopes:", [(s["key"], s["excess_admissions"]) for s in m3["cost_scenario"]["scopes"][:4]])

    con.execute(f"COPY model_county_oe TO '{ROOT / 'exports' / 'tableau' / 'county_overview_with_oe.csv'}' (HEADER, DELIMITER ',')")
    con.close()

    results = {
        "model1_county_oe": m1a,
        "model1b_longitudinal_did": m1b,
        "model2_hrrp_equity": m2,
        "model3_ed_and_scenarios": m3,
    }
    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved -> {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
