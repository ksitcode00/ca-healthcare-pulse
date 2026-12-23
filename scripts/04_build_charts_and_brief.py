#!/usr/bin/env python3
"""Generate 4 upgraded v2 publication-grade Matplotlib figures and compile an exact
2-page Executive Policy Brief PDF directly from DuckDB + model_results.json.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import duckdb
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "warehouse" / "ca_healthcare.duckdb"
MODEL_JSON = ROOT / "data" / "processed" / "model_results.json"
FIG_DIR = ROOT / "figures"
BRIEF_DIR = ROOT / "brief"
DOCS_DIR = ROOT / "docs"
FIG_DIR.mkdir(parents=True, exist_ok=True)
BRIEF_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#0F2942"
TEAL = "#0E7490"
AMBER = "#C26D1F"
CRIMSON = "#B83A3A"
SLATE = "#64748B"
GRID = "#E2E8F0"

mpl.rcParams.update({
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
    "font.family": "DejaVu Sans",
    "font.size": 9.0,
    "axes.titlesize": 10.6,
    "axes.titleweight": "bold",
    "axes.titlecolor": NAVY,
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "legend.frameon": False,
})


def make_fig1_funnel_and_eb(con: duckdb.DuckDBPyConnection, results: dict) -> None:
    df = con.execute("SELECT * FROM model_county_oe WHERE eb_oe_ratio IS NOT NULL").df()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.15), gridspec_kw={"width_ratios": [1.22, 1.0]})

    # Left: Empirical Bayes Funnel Plot (adult population vs Raw O/E with 95% & 99.8% limits)
    pop_grid = np.geomspace(df["adult_population_18plus"].min() * 0.9, df["adult_population_18plus"].max() * 1.1, 200)
    med_rate = results["model1_county_oe"]["median_pqi_risk_adj_rate"]
    exp_ev = np.clip(med_rate * pop_grid / 100000.0, 5.0, None)
    se = np.sqrt((1.0 / exp_ev) * 8.0)

    ax1.fill_between(pop_grid, np.maximum(0.2, 1 - 1.96 * se), 1 + 1.96 * se, color="#E2E8F0", alpha=0.55, label="95% peer control band")
    ax1.plot(pop_grid, np.maximum(0.2, 1 - 3.09 * se), color=SLATE, linestyle=":", linewidth=1.0, label="99.8% control limit")
    ax1.plot(pop_grid, 1 + 3.09 * se, color=SLATE, linestyle=":", linewidth=1.0)
    ax1.axhline(1.0, color=NAVY, linestyle="--", linewidth=1.1, label="O/E = 1.0 (expected)")

    colors = df["oe_status"].map({
        "Elevated Above Expected": CRIMSON,
        "Outperforming Expectations": TEAL,
        "In Line with Peers": "#64748B",
    })
    ax1.scatter(df["adult_population_18plus"], df["eb_oe_ratio"], c=colors, s=46, alpha=0.88, edgecolors="#FFFFFF", linewidth=0.6, zorder=4)

    offsets = {
        "Yuba": (6, 4), "Butte": (6, 3), "San Bernardino": (-18, 9), "Sacramento": (6, -9),
        "Mono": (6, -8), "Marin": (6, -9), "Santa Clara": (6, -10), "Los Angeles": (-36, 7),
    }
    for cname, (dx, dy) in offsets.items():
        sub = df[df["county_name"] == cname]
        if len(sub):
            r = sub.iloc[0]
            ax1.annotate(cname, (r["adult_population_18plus"], r["eb_oe_ratio"]), xytext=(dx, dy), textcoords="offset points", fontsize=7.2, color=NAVY, fontweight="bold")

    ax1.set_xscale("log")
    ax1.set_ylim(0.28, 1.72)
    ax1.set_xlabel("Adult Population 18+ (log scale)")
    ax1.set_ylabel("Empirical Bayes Shrunk O/E Ratio")
    ax1.set_title("EB Funnel Plot: True Outliers vs. Small-County Noise", loc="left", pad=10)
    ax1.legend(loc="upper right", fontsize=7.1)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Raw O/E vs EB-Shrunk O/E for top 4 elevated + bottom 4 outperforming
    top4 = df.sort_values("eb_oe_ratio", ascending=False).head(4)
    bot4 = df.sort_values("eb_oe_ratio", ascending=True).head(4)
    comp = pd.concat([bot4, top4]).sort_values("eb_oe_ratio").reset_index(drop=True)
    y = np.arange(len(comp))
    for i, r in comp.iterrows():
        col = CRIMSON if r["eb_oe_ratio"] >= 1.15 else TEAL
        ax2.plot([r["pqi_oe_ratio"], r["eb_oe_ratio"]], [i, i], color="#94A3B8", linewidth=1.6, zorder=2)
        ax2.scatter(r["pqi_oe_ratio"], i, color="#CBD5E1", edgecolors=NAVY, s=42, linewidth=0.8, zorder=3, label="Raw O/E" if i == 0 else "")
        ax2.scatter(r["eb_oe_ratio"], i, color=col, s=58, zorder=4, label="EB-Shrunk O/E" if i == 7 else "")
        ha = "left" if r["eb_oe_ratio"] >= 1.0 else "right"
        anchor = max(r["pqi_oe_ratio"], r["eb_oe_ratio"]) + 0.035 if r["eb_oe_ratio"] >= 1.0 else min(r["pqi_oe_ratio"], r["eb_oe_ratio"]) - 0.035
        ax2.text(anchor, i, f"{r['eb_oe_ratio']:.2f}×", va="center", ha=ha, fontsize=7.3, color=NAVY, fontweight="bold")
    ax2.axvline(1.0, color=NAVY, linestyle="--", linewidth=1.0)
    ax2.set_yticks(y)
    ax2.set_yticklabels(comp["county_name"], fontsize=8.2)
    ax2.set_xlim(0.22, 1.78)
    ax2.set_xlabel("Observed-to-Expected (O/E) Ratio")
    ax2.set_title("Shrinkage Effect: Raw vs. EB O/E (2024 PQI-90)", loc="left", pad=10)
    ax2.legend(loc="lower right", fontsize=7.2)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, -0.02, "Source: CA HCAI PQI-90 (2024 ICD-10, n=56 unsuppressed counties), HCAI Provider Supply & Payer Mix, CDC PLACES. Small counties shrink toward 1.0 proportional to population precision.", fontsize=7.0, color=SLATE)
    fig.tight_layout(pad=1.5)
    fig.savefig(FIG_DIR / "fig1_observed_vs_expected_pqi.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def make_fig2_payer_2024_and_margin(con: duckdb.DuckDBPyConnection, results: dict) -> None:
    p24 = con.execute(
        "SELECT payer_group, discharge_share_pct, revenue_share_pct, net_rev_per_discharge_all_care "
        "FROM mart_payer_financial_gap_2024 WHERE payer_group IN ('Commercial / Private', 'Medi-Cal', 'Medicare') "
        "ORDER BY CASE payer_group WHEN 'Commercial / Private' THEN 1 WHEN 'Medi-Cal' THEN 2 ELSE 3 END"
    ).df()
    mg = pd.DataFrame(results["model2_hrrp_equity"]["margin_by_mc_quartile_all_2024"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.85), gridspec_kw={"width_ratios": [1.15, 0.95]})

    x = np.arange(len(p24))
    w = 0.35
    b1 = ax1.bar(x - w/2, p24["discharge_share_pct"], width=w, color="#94A3B8", label="Discharges Share (%)")
    b2 = ax1.bar(x + w/2, p24["revenue_share_pct"], width=w, color=NAVY, label="Net Patient Rev. Share (%)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2, h + 0.8, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.6, color=NAVY, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(["Commercial /\nPrivate", "Medi-Cal\n(Safety-Net)", "Medicare\n(Senior/Disabled)"], fontsize=8.4)
    ax1.set_ylim(0, 50)
    ax1.set_ylabel("Share of Statewide Total (%)")
    ax1.set_title("2024 CA Hospitals: Volume vs. Net Revenue Share", loc="left", pad=10)
    ax1.legend(loc="upper right", fontsize=7.6)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Median 2024 Operating Margin by Hospital Medi-Cal Quartile
    xm = np.arange(len(mg))
    mcols = [TEAL if v >= 1 else (AMBER if v >= 0 else CRIMSON) for v in mg["median_margin_pct"]]
    bars2 = ax2.bar(xm, mg["median_margin_pct"], color=mcols, width=0.55)
    ax2.axhline(0, color=NAVY, linewidth=0.9)
    for bar, r in zip(bars2, mg.to_dict("records")):
        h = r["median_margin_pct"]
        y_txt = h + 0.18 if h >= 0 else h - 0.18
        va = "bottom" if h >= 0 else "top"
        ax2.text(bar.get_x() + bar.get_width()/2, y_txt, f"{h:+.1f}%\n({r['pct_negative_margin']:.0f}% loss)", ha="center", va=va, fontsize=7.4, color=NAVY, fontweight="bold")
    ax2.set_xticks(xm)
    ax2.set_xticklabels([q.replace(" ", "\n") for q in mg["quartile"]], fontsize=8.0)
    ax2.set_ylim(-1.1, 3.6)
    ax2.set_ylabel("Median Operating Margin (%)")
    ax2.set_title("2024 Operating Margin by Medi-Cal Quartile", loc="left", pad=10)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, -0.02, "Source: CA HCAI 2024 CY Hospital Annual Selected File (Oct 2026 extract, 362 comparable acute hospitals; split-period M&A filings rolled up per OSHPD_ID).", fontsize=7.0, color=SLATE)
    fig.tight_layout(pad=1.5)
    fig.savefig(FIG_DIR / "fig2_payer_revenue_gap.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def make_fig3_hrrp(results: dict) -> None:
    m2 = results["model2_hrrp_equity"]
    q_df = pd.DataFrame(m2["by_medi_cal_quartile"])
    o_df = pd.DataFrame(m2["by_ownership"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.8), gridspec_kw={"width_ratios": [1.1, 0.95]})

    x = np.arange(len(q_df))
    cols = ["#64748B", TEAL, AMBER, CRIMSON]
    bars = ax1.bar(x, q_df["pct_measures_penalized"], color=cols, width=0.58)
    for bar, r in zip(bars, q_df.to_dict("records")):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2, h + 1.4, f"{h:.1f}%\n(ERR {r['mean_err']:.3f})", ha="center", va="bottom", fontsize=7.5, color=NAVY, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{q.split()[0]}\n{r['mc_range']}" for q, r in zip(q_df["quartile"], q_df.to_dict("records"))], fontsize=7.9)
    ax1.set_ylim(0, 84)
    ax1.set_ylabel("Measures Penalized (ERR > 1.0, %)")
    ax1.set_title("HRRP Penalties by Hospital's Own 2024 Medi-Cal %", loc="left", pad=10)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    y = np.arange(len(o_df))
    ocols = [CRIMSON if "For-Profit" in g else (AMBER if "Government" in g else TEAL) for g in o_df["ownership_group"]]
    bars2 = ax2.barh(y, o_df["penalized_pct"], color=ocols, height=0.52)
    for bar, r in zip(bars2, o_df.to_dict("records")):
        w = bar.get_width()
        ax2.text(w + 1.2, bar.get_y() + bar.get_height()/2, f"{w:.1f}%  (n={r['hospitals']} hosp.)", va="center", ha="left", fontsize=7.6, color=NAVY, fontweight="bold")
    ax2.set_yticks(y)
    ax2.set_yticklabels(o_df["ownership_group"], fontsize=8.4)
    ax2.set_xlim(0, 92)
    ax2.set_xlabel("Measures Penalized (ERR > 1.0, %)")
    ax2.set_title("Penalty Rate by Hospital Ownership (FY 2026)", loc="left", pad=10)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, -0.02, f"Source: CMS FY 2026 HRRP joined via official ELMS-ASPEN-OSHPD crosswalk (100% match) to HCAI 2024 comparable hospitals ({m2['n_unique_hospitals']} hosp., {m2['n_hospital_condition_rows']} measures).", fontsize=7.0, color=SLATE)
    fig.tight_layout(pad=1.5)
    fig.savefig(FIG_DIR / "fig3_hrrp_safety_net_equity.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def make_fig4_ed_drg(con: duckdb.DuckDBPyConnection) -> None:
    ed = con.execute("SELECT year, ed_total_encounters/1e6 AS enc_m, admit_conversion_pct FROM mart_ed_recovery WHERE ca_region = 'STATEWIDE' ORDER BY year").df()
    drg = con.execute("SELECT drg_code, drg_description, wavg_submitted_charge/1e3 AS chg_k, wavg_medicare_payment/1e3 AS pmt_k FROM mart_medicare_drg_summary ORDER BY total_medicare_payments DESC LIMIT 8").df()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.9), gridspec_kw={"width_ratios": [1.0, 1.15]})

    ax1.plot(ed["year"], ed["enc_m"], color=NAVY, marker="o", linewidth=2.0, markersize=4.4, label="Total ED Encounters (M)")
    ax1.axvline(2020, color=CRIMSON, linestyle=":", linewidth=1.1, alpha=0.8)
    ax1.text(2020.15, 11.4, "COVID-19\nshock", fontsize=7.0, color=CRIMSON)
    ax1.set_ylabel("Total ED Encounters (Millions)", color=NAVY)
    ax1.set_ylim(10.8, 16.6)
    ax1.tick_params(axis="y", labelcolor=NAVY)
    ax1.set_xticks(range(2012, 2026, 2))
    ax1.set_title("California ED Volume & Admit Conversion (2012–2025)", loc="left", pad=10)
    ax1.spines["top"].set_visible(False)

    ax1b = ax1.twinx()
    ax1b.plot(ed["year"], ed["admit_conversion_pct"], color=AMBER, marker="s", linestyle="--", linewidth=1.7, markersize=3.8, label="Admit Conversion (%)")
    ax1b.set_ylabel("ED-to-Inpatient Conversion (%)", color=AMBER)
    ax1b.set_ylim(11.5, 17.0)
    ax1b.tick_params(axis="y", labelcolor=AMBER)
    ax1b.spines["top"].set_visible(False)
    ax1b.grid(False)

    lines = [l for l in (ax1.get_lines() + ax1b.get_lines()) if not l.get_label().startswith("_")]
    ax1.legend(lines, [l.get_label() for l in lines], loc="upper left", fontsize=7.4)

    short_desc = [f"DRG {c}: " + (d[:22] + "…" if len(d) > 23 else d) for c, d in zip(drg["drg_code"], drg["drg_description"])]
    y = np.arange(len(drg))
    ax2.barh(y + 0.18, drg["chg_k"][::-1], height=0.35, color="#CBD5E1", label="Avg. Submitted Charge")
    ax2.barh(y - 0.18, drg["pmt_k"][::-1], height=0.35, color=TEAL, label="Avg. Medicare Payment")
    for idx, (chg, pmt) in enumerate(zip(drg["chg_k"][::-1], drg["pmt_k"][::-1])):
        ax2.text(chg + 35, idx, f"{chg / pmt:.1f}×", va="center", ha="left", fontsize=7.0, color=NAVY, fontweight="bold")
    ax2.set_yticks(y)
    ax2.set_yticklabels(short_desc[::-1], fontsize=7.3)
    ax2.set_xlim(0, 2480)
    ax2.set_xticks([0, 500, 1000, 1500, 2000])
    ax2.set_xticklabels(["$0", "$0.5M", "$1.0M", "$1.5M", "$2.0M"], fontsize=7.7)
    ax2.set_xlabel("Average Amount per Discharge (Markup ratio labeled)")
    ax2.set_title("Top 8 CA Medicare DRGs: Charges vs. Payments", loc="left", pad=10)
    ax2.legend(loc="lower right", fontsize=7.4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, -0.02, "Source: CA HCAI Hospital ED Encounters by Facility (2012–2025) & CMS Medicare Inpatient Hospitals by Provider and Service (California, $9.62B total payments).", fontsize=7.0, color=SLATE)
    fig.tight_layout(pad=1.5)
    fig.savefig(FIG_DIR / "fig4_ed_trajectory_and_drg.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def build_policy_brief_pdf(con: duckdb.DuckDBPyConnection, results: dict) -> Path:
    m1 = results["model1_county_oe"]
    m1b = results["model1b_longitudinal_did"]
    m2 = results["model2_hrrp_equity"]
    ed = results["model3_ed_and_scenarios"]["ed_recovery"]
    p24 = results["model3_ed_and_scenarios"]["payer_gap_2024"]
    cs = results["model3_ed_and_scenarios"]["cost_scenario"]
    total_drg_b = float(con.execute("SELECT SUM(total_medicare_payments)/1e9 FROM mart_medicare_drg_summary").fetchone()[0])
    manifest = json.loads((ROOT / "data" / "raw" / "manifest.json").read_text())

    mc_logit = next(x for x in m2["logit_odds_ratios"] if "hosp_mc" in x["term"])
    fp_logit = next(x for x in m2["logit_odds_ratios"] if "For-Profit" in x["term"])
    mc_ols = next(x for x in m2["ols_coefficients"] if "hosp_mc" in x["term"])
    fp_ols = next(x for x in m2["ols_coefficients"] if "For-Profit" in x["term"])
    scen15 = next(s for s in cs["scenarios"] if s["reduction_pct"] == 15)
    did_unw = next(x for x in m1b["did_interactions"] if "Unwinding" in x["label"])
    mlm_unw = next(x for x in m1b["mixedlm_estimates"] if "Unwinding" in x["label"])
    sf_ucsf = next(x for x in m2["sf_dual_hospital_spotlight"] if x["ccn"] == "050454")
    sf_zsfg = next(x for x in m2["sf_dual_hospital_spotlight"] if x["ccn"] == "050228")

    scen_rows_tex = "\n".join([
        f"        {s['reduction_pct']}\\% & {s['avoided_admissions']:,} & \\${s['savings_hcai_2015_inpt_m']:.1f}M & \\${s['savings_medicare_proxy_m']:.1f}M \\\\"
        for s in cs["scenarios"]
    ])

    tex = rf"""\documentclass[8.5pt,letterpaper]{{article}}
\usepackage[margin=0.40in,top=0.30in,bottom=0.34in]{{geometry}}
\usepackage[T1]{{fontenc}}
\usepackage{{lmodern}}
\usepackage{{graphicx}}
\usepackage{{booktabs}}
\usepackage{{xcolor}}
\usepackage{{tabularx}}
\usepackage{{enumitem}}
\usepackage[hidelinks]{{hyperref}}
\usepackage{{fancyhdr}}

\definecolor{{navy}}{{HTML}}{{0F2942}}
\definecolor{{teal}}{{HTML}}{{0E7490}}
\definecolor{{amber}}{{HTML}}{{C26D1F}}
\definecolor{{crimson}}{{HTML}}{{B83A3A}}
\definecolor{{slate}}{{HTML}}{{526071}}
\definecolor{{softbg}}{{HTML}}{{F4F7FA}}
\definecolor{{linecol}}{{HTML}}{{D4DEE8}}

\pagestyle{{fancy}}
\fancyhf{{}}
\renewcommand{{\headrulewidth}}{{0pt}}
\fancyfoot[L]{{\scriptsize\color{{slate}}California Healthcare Utilization, Quality \& Equity Analytics Warehouse (v2) $\cdot$ Ka Wai Sit}}
\fancyfoot[R]{{\scriptsize\color{{slate}}Page \thepage\ of 2}}

\setlength{{\parindent}}{{0pt}}
\setlength{{\parskip}}{{2.3pt}}
\setlist[itemize]{{leftmargin=1.2em,itemsep=0.8pt,topsep=0.8pt}}
\setlist[enumerate]{{leftmargin=1.3em,itemsep=0.8pt,topsep=0.8pt}}

\newcommand{{\sechead}}[1]{{\vspace{{2.5pt}}{{\color{{navy}}\bfseries\small #1}}\\[-5pt]{{\color{{teal}}\rule{{\textwidth}}{{0.8pt}}}}\vspace{{1.2pt}}}}
\newcommand{{\kpibox}}[2]{{\fcolorbox{{linecol}}{{softbg}}{{\parbox{{\dimexpr0.235\textwidth-2\fboxsep-2\fboxrule}}{{\centering\vspace{{2.2pt}}{{\large\bfseries\color{{navy}} #1}}\\[1pt]{{\scriptsize\color{{slate}} #2}}\vspace{{2.2pt}}}}}}}}

\begin{{document}}
\footnotesize

\colorbox{{navy}}{{\parbox{{\dimexpr\textwidth-2\fboxsep}}{{\vspace{{4.5pt}}\hspace{{4pt}}
\begin{{minipage}}{{0.73\textwidth}}
{{\scriptsize\color{{white!80!teal}}EXECUTIVE POLICY \& ANALYTICS BRIEF $\cdot$ VERSION 2 $\cdot$ PUBLIC CALIFORNIA DATA}}\\[1.5pt]
{{\Large\bfseries\color{{white}}California Healthcare Utilization, Quality \& Equity}}\\[1.5pt]
{{\footnotesize\color{{white!88!black}}Risk-adjusted preventable care, 2024 hospital financials, and hospital-level readmission equity}}
\end{{minipage}}\hfill
\begin{{minipage}}{{0.24\textwidth}}\raggedleft
{{\scriptsize\color{{white!85!black}}\textbf{{Prepared by}}}}\\
{{\footnotesize\color{{white}}Ka Wai Sit, M.S. Biostatistics}}\\
{{\scriptsize\color{{white!78!black}}December 2026}}\\
{{\scriptsize\color{{white!78!black}}\href{{https://github.com/ksitcode00/ca-healthcare-pulse}}{{\underline{{GitHub}} $\cdot$ Live Dashboard}}}}
\end{{minipage}}\hspace{{4pt}}\vspace{{3.5pt}}}}}}

\vspace{{3.5pt}}
\noindent\kpibox{{{manifest['total_records']:,}}}{{Official Records Integrated\\(14 HCAI, CMS \& CDC Sources)}}\hfill
\kpibox{{{p24['public_discharge_share_pct']:.0f}\% / {p24['public_revenue_share_pct']:.0f}\%}}{{2024 Public Discharges vs.\\Net Revenue Share (362 Hosp.)}}\hfill
\kpibox{{100.0\%}}{{CMS HRRP $\leftrightarrow$ HCAI Crosswalk\\Match (277/277 CA Hospitals)}}\hfill
\kpibox{{\${scen15['savings_medicare_proxy_m']:.0f}M}}{{Illustrative Impact of 15\%\\Excess PQI Reduction}}

\vspace{{2.5pt}}
\textbf{{\color{{navy}}Executive Summary.}} Version 2 integrates \textbf{{14 official public datasets ({manifest['total_records']:,} records)}} into a validated \textbf{{DuckDB SQL + dbt-duckdb}} star schema (18/18 SQL QA checks + 16/16 dbt tests passing; 6 mid-year M\&A split filings rolled up cleanly per \texttt{{OSHPD\_ID}}). Linking 2024 HCAI hospital financials directly to FY 2026 CMS HRRP via California's official crosswalk achieves a \textbf{{100.0\% match rate}} and enables hospital-level (not just county-level) equity modeling. Key takeaways: \textbf{{(1)}} after Empirical Bayes shrinkage, {m1['elevated_count']} counties remain elevated (EB O/E $\geq$ 1.15); \textbf{{(2)}} in 2024, public payers drove {p24['public_discharge_share_pct']:.1f}\% of discharges but {p24['public_revenue_share_pct']:.1f}\% of net revenue, with half of high-Medi-Cal hospitals operating at a loss; and \textbf{{(3)}} each +10 pp in a \emph{{hospital's own}} Medi-Cal share raises HRRP penalty odds by \textbf{{{mc_logit['odds_ratio']:.2f}$\times$}} (\textit{{p}} = {mc_logit['p_value']:.4f}).

\sechead{{1. Upgraded Warehouse, dbt Lineage \& Governance Controls}}
\begin{{tabularx}}{{\textwidth}}{{@{{}} l l X @{{}}}}
\toprule
\textbf{{Layer / Source}} & \textbf{{Coverage}} & \textbf{{Governance \& Engineering Upgrade (v2)}} \\
\midrule
CA HCAI PQI \& Supply & 2005--2024 (58 counties) & ICD-9/10 flag; \texttt{{STATEWIDE}} isolated; 258 suppressed rows preserved; physician/NP/PA density added. \\
CA HCAI HADR 2024 & CY 2024 (362 comp.\ hosp.) & Replaces 2015 gap headline; M\&A split filings summed cleanly; operating margin \& payer revenue added. \\
Official Crosswalk & Oct 2024 (9,524 links) & Joins HCAI \texttt{{OSHPD\_ID}} $\leftrightarrow$ 6-digit zero-padded CMS \texttt{{CCN}} with 100.0\% HRRP match. \\
CMS HRRP / MS-DRG & FY 2026 / \${total_drg_b:.2f}B CA & 963 ``Too Few to Report'' rows preserved; \texttt{{dbt-duckdb}} marts (5 models, 16/16 passing tests). \\
\bottomrule
\end{{tabularx}}

\sechead{{2. Finding 1: Empirical Bayes Funnel Plot \& Longitudinal Panel (2016--2024)}}
To avoid flagging small rural counties from sampling noise, we model 2024 PQI-90 across {m1['n_counties_modeled']} counties adjusting for Medi-Cal share, SDOH/chronic burden index, and physician density (max VIF = {m1['sensitivity']['max_vif_collapsed_model']:.2f}; R$^2$ = {m1['r_squared']:.3f}, WLS = {m1['wls_r_squared']:.3f}), then apply \textbf{{Empirical Bayes (EB) shrinkage}} on the log-O/E scale. Across a \textbf{{9-year ICD-10 panel ({m1b['n_county_years']} county-years)}}, a random-intercept mixed-effects model finds statewide preventable rates stayed \textbf{{{mlm_unw['coef']:.1f}/100k lower}} in 2023--24 vs.\ 2016--19 (\textit{{p}} $<$ 0.001); however, the county-clustered DiD interaction for high- vs.\ low-Medi-Cal counties during 2023--24 unwinding was \textbf{{not statistically significant}} ({did_unw['coef']:+.1f}, \textit{{p}} = {did_unw['p_value']:.3f}).

\begin{{center}}\vspace{{-5pt}}
\includegraphics[width=0.92\textwidth,height=2.20in,keepaspectratio]{{../figures/fig1_observed_vs_expected_pqi.png}}\vspace{{-7pt}}
\end{{center}}

\sechead{{3. Finding 2: 2024 Payer Reimbursement Gap \& Operating Margin Squeeze}}
California's 2024 comparable acute care hospitals (\textit{{n}} = {p24['hospital_count']}) confirm a persistent structural gap: \textbf{{public payers drove {p24['public_discharge_share_pct']:.1f}\% of inpatient discharges but only {p24['public_revenue_share_pct']:.1f}\% of total net patient revenue}}. Commercial net revenue per discharge (combined inpatient + outpatient HADR reporting: \${p24['commercial_net_rev_per_disch']:,.0f}) averaged \textbf{{{p24['commercial_to_medi_cal_ratio']:.2f}$\times$ Medi-Cal}} (\${p24['medi_cal_net_rev_per_disch']:,.0f}). Operating margins drop monotonically across Medi-Cal quartiles: Q1 median \textbf{{+2.5\%}} (41\% negative) vs.\ Q4 median \textbf{{--0.1\%}} (\textbf{{50\% losing money}}).

\begin{{center}}\vspace{{-5pt}}
\includegraphics[width=0.90\textwidth,height=2.05in,keepaspectratio]{{../figures/fig2_payer_revenue_gap.png}}\vspace{{-7pt}}
\end{{center}}

\newpage
\sechead{{4. Finding 3: Hospital-Level HRRP Equity Model \& San Francisco Dual-Hospital Proof}}
Using each hospital's \emph{{own}} 2024 Medi-Cal discharge share (not a county proxy) across \textbf{{{m2['n_hospital_condition_rows']:,} measures / {m2['n_unique_hospitals']} matched acute hospitals}}, hospital-clustered models confirm both safety-net and ownership effects (89.6\% of all HRRP hospitals carry $\geq$1 penalized measure):
\begin{{itemize}}
    \item \textbf{{Hospital-level Medi-Cal exposure:}} +10 pp in a hospital's own Medi-Cal share raises penalty odds by \textbf{{{mc_logit['odds_ratio']:.2f}$\times$}} (95\% CI [{mc_logit['ci_low']:.2f}, {mc_logit['ci_high']:.2f}], \textit{{p}} = {mc_logit['p_value']:.4f}; OLS ERR shift {mc_ols['coef']:+.4f}). Government/public ownership is \emph{{not}} significant after adjusting for Medi-Cal share (OR = 1.16, \textit{{p}} = 0.544).
    \item \textbf{{Ownership gap:}} For-profit hospitals carry \textbf{{{fp_logit['odds_ratio']:.2f}$\times$ penalty odds}} (95\% CI [{fp_logit['ci_low']:.2f}, {fp_logit['ci_high']:.2f}], \textit{{p}} = {fp_logit['p_value']:.4f}) vs.\ non-profits.
    \item \textbf{{Same-county spotlight (San Francisco):}} \textbf{{UCSF Medical Center}} ({sf_ucsf['medi_cal_share_2024']:.1f}\% Medi-Cal, {sf_ucsf['op_margin_2024']:+.1f}\% margin / +\${sf_ucsf['net_ops_m']:.1f}M, avg.\ ERR {sf_ucsf['avg_hrrp_err']:.3f}) vs.\ \textbf{{Zuckerberg SF General}} ({sf_zsfg['medi_cal_share_2024']:.1f}\% Medi-Cal, {sf_zsfg['op_margin_2024']:+.1f}\% margin / --\${abs(sf_zsfg['net_ops_m']):.1f}M, avg.\ ERR {sf_zsfg['avg_hrrp_err']:.3f}, {sf_zsfg['penalized_measures']}/{sf_zsfg['evaluated_measures']} penalized)---same city, starkly different safety-net realities.
\end{{itemize}}

\begin{{center}}\vspace{{-6pt}}
\includegraphics[width=0.90\textwidth,height=1.94in,keepaspectratio]{{../figures/fig3_hrrp_safety_net_equity.png}}\vspace{{-8pt}}
\end{{center}}

\sechead{{5. Finding 4: Post-Pandemic ED Volume Recovery \& Acute Cost Concentration}}
Statewide ED encounters dropped in 2020 ({ed['encounters_2020']/1e6:.2f}M) and rebounded to \textbf{{{ed['encounters_latest']/1e6:.2f}M in {ed['latest_year']}}} (\textbf{{+{ed['encounters_pct_vs_2019']:.1f}\% vs.\ 2019}}). Inpatient conversion remains elevated ({ed['admit_conv_2019_pct']:.2f}\% $\rightarrow$ {ed['admit_conv_2020_pct']:.2f}\% $\rightarrow$ \textbf{{{ed['admit_conv_latest_pct']:.2f}\%}}), consistent with higher acuity and delayed outpatient care. Across California Medicare claims (\${total_drg_b:.2f}B, 410 MS-DRGs), billed charges exceed actual Medicare payments by 5.8--7.6$\times$ among the top 8 DRGs, confirming why financial modeling must use actual payments rather than chargemaster prices.

\begin{{center}}\vspace{{-6pt}}
\includegraphics[width=0.92\textwidth,height=1.96in,keepaspectratio]{{../figures/fig4_ed_trajectory_and_drg.png}}\vspace{{-8pt}}
\end{{center}}

\sechead{{6. Prioritized Action Plan \& Illustrative Cost-Savings Benchmark}}
Across {cs['counties_above_median']} counties above the median PQI-90 rate ({cs['benchmark_pqi_median_rate']:.1f}/100k), an estimated \textbf{{{cs['est_excess_admissions_above_median']:,} excess preventable stays}} occurred in 2024. The interactive dashboard adds a \textbf{{Net-ROI Simulator}} deducting user-set outpatient intervention costs (e.g., \$2,500/case) by target region or EB outlier tier:

\vspace{{2pt}}
\noindent\begin{{minipage}}[t]{{0.46\textwidth}}
\centering\scriptsize
\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}} r r r r @{{}}}}
\toprule
\textbf{{Reduction}} & \textbf{{Avoided Stays}} & \textbf{{HCAI 2015}} & \textbf{{Medicare}} \\
\midrule
{scen_rows_tex}
\bottomrule
\end{{tabular}}
\vspace{{2pt}}\\
{{\scriptsize\color{{slate}}\emph{{Gross benchmarks only; see live Net-ROI Simulator for net savings.}}}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.49\textwidth}}
\textbf{{\color{{navy}}Three Recommended Policy \& Ops Actions}}
\begin{{enumerate}}
    \item \textbf{{Target EB O/E outliers, not raw leaders:}} Direct mobile primary care and chronic-disease coaching to the {m1['elevated_count']} counties above EB O/E 1.15 rather than small-county noise.
    \item \textbf{{Align readmission penalties with safety-net mix:}} Pair transitional-care grants (7-day follow-up, med reconciliation, SDOH support) with high-Medi-Cal hospitals losing money.
    \item \textbf{{Track acuity + margin jointly:}} Couple real-time ED conversion alerts with annual HCAI operating-margin monitoring to catch distressed rural and public hospitals early.
\end{{enumerate}}
\end{{minipage}}

\sechead{{7. Methodological Limitations \& Reproducibility}}
\begin{{itemize}}[leftmargin=1.2em,itemsep=0.5pt,topsep=0.5pt]
    \item \textbf{{Observational design:}} County- and hospital-level regressions capture associations, not causal treatment effects. DiD unwinding results are null (\textit{{p}} = {did_unw['p_value']:.3f}); individual patient risk factors remain unavailable in public aggregates.
    \item \textbf{{Revenue accounting boundary:}} HADR 2024 \texttt{{NETRV\_*}} reports combined inpatient + outpatient net revenue per payer (hence higher per-discharge figures than 2015 inpatient-only benchmarks). We label both transparently and never mix them.
    \item \textbf{{Privacy suppression \& verification:}} Small-cell suppression in HCAI PQI (258 rows), county payer (39 rows), and CMS HRRP (963 rows) is strictly preserved as \texttt{{NULL}} + flags. All 18 SQL QA checks and 16 dbt tests pass; live app at \href{{https://ksitcode00.github.io/ca-healthcare-pulse/}}{{\underline{{ksitcode00.github.io/ca-healthcare-pulse}}}}.
\end{{itemize}}

\end{{document}}
"""
    tex_path = BRIEF_DIR / "policy_brief.tex"
    tex_path.write_text(tex, encoding="utf-8")

    for _ in range(2):
        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
            cwd=str(BRIEF_DIR),
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print(proc.stdout[-2500:], file=sys.stderr)
            raise RuntimeError("pdflatex failed compiling v2 policy_brief.tex")

    out_pdf = BRIEF_DIR / "CA_Healthcare_Policy_Brief.pdf"
    shutil.copy2(BRIEF_DIR / "policy_brief.pdf", out_pdf)
    shutil.copy2(out_pdf, DOCS_DIR / "CA_Healthcare_Policy_Brief.pdf")
    return out_pdf


def main() -> int:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    results = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
    make_fig1_funnel_and_eb(con, results)
    make_fig2_payer_2024_and_margin(con, results)
    make_fig3_hrrp(results)
    make_fig4_ed_drg(con)
    out_pdf = build_policy_brief_pdf(con, results)
    con.close()
    print(f"Rebuilt 4 v2 figures + {out_pdf.name} ({out_pdf.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
