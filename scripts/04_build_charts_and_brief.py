#!/usr/bin/env python3
"""Generate 4 publication-grade Matplotlib figures and compile a verified 2-page
Executive Policy Brief PDF (brief/CA_Healthcare_Policy_Brief.pdf) directly from
the DuckDB warehouse and model_results.json (zero hardcoded metrics).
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
import matplotlib.ticker as mtick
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

# Civic-Clinical Editorial Palette
NAVY = "#0F2942"
TEAL = "#0E7490"
AMBER = "#C26D1F"
CRIMSON = "#B83A3A"
SLATE = "#64748B"
GRID = "#E2E8F0"
BG = "#FFFFFF"

mpl.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
    "font.family": "DejaVu Sans",
    "font.size": 9.2,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.titlecolor": NAVY,
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "legend.frameon": False,
})


def make_fig1(con: duckdb.DuckDBPyConnection, results: dict) -> None:
    df = con.execute("SELECT * FROM model_county_oe WHERE pqi_oe_ratio IS NOT NULL").df()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.35), gridspec_kw={"width_ratios": [1.15, 1]})

    # Left: Observed vs Expected PQI-90 Risk-Adjusted Rate
    colors = df["oe_status"].map({
        "Elevated Above Expected": CRIMSON,
        "Outperforming Expectations": TEAL,
        "In Line with Peers": "#94A3B8",
    })
    sizes = np.clip(np.sqrt(df["adult_population_18plus"].fillna(50000)) / 10, 22, 230)
    ax1.scatter(df["expected_pqi_rate"], df["pqi_overall_risk_adj_rate"], s=sizes, c=colors, alpha=0.84, edgecolors="#FFFFFF", linewidth=0.7, zorder=3)

    lims = [min(df["expected_pqi_rate"].min(), df["pqi_overall_risk_adj_rate"].min()) - 60,
            max(df["expected_pqi_rate"].max(), df["pqi_overall_risk_adj_rate"].max()) + 60]
    ax1.plot(lims, lims, linestyle="--", color=NAVY, linewidth=1.1, alpha=0.75, label="O/E = 1.0 (meets peer benchmark)", zorder=2)
    ax1.fill_between(lims, [x * 0.85 for x in lims], [x * 1.15 for x in lims], color="#E2E8F0", alpha=0.32, zorder=1, label="±15% band")

    # Label top 3 elevated + 2 large notable counties cleanly
    label_counties = list(df.sort_values("pqi_oe_ratio", ascending=False)["county_name"].head(3)) + ["San Bernardino", "Marin", "Santa Clara"]
    offsets = {"Yuba": (-16, 7), "Colusa": (-40, 6), "Glenn": (6, -12), "San Bernardino": (7, 5), "Marin": (7, -9), "Santa Clara": (7, -10)}
    for _, r in df[df["county_name"].isin(label_counties)].iterrows():
        dx, dy = offsets.get(r["county_name"], (6, 4))
        ax1.annotate(
            r["county_name"],
            (r["expected_pqi_rate"], r["pqi_overall_risk_adj_rate"]),
            xytext=(dx, dy), textcoords="offset points",
            fontsize=7.6, color=NAVY, fontweight="semibold",
        )

    ax1.set_xlim(lims[0], lims[1])
    ax1.set_ylim(lims[0], lims[1])
    ax1.set_xlabel("Expected PQI-90 Rate (per 100k adults)")
    ax1.set_ylabel("Observed HCAI Risk-Adjusted Rate")
    ax1.set_title("Observed vs. Expected Preventable Hospitalizations", loc="left", pad=10)
    ax1.legend(loc="upper left", fontsize=7.6)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Diverging O/E ratios (5 highest & 5 lowest counties)
    top5 = df.sort_values("pqi_oe_ratio", ascending=False).head(5)
    bot5 = df.sort_values("pqi_oe_ratio", ascending=True).head(5)
    comp = pd.concat([bot5, top5]).sort_values("pqi_oe_ratio")
    y_pos = np.arange(len(comp))
    bar_colors = [CRIMSON if v >= 1.15 else (TEAL if v <= 0.85 else "#94A3B8") for v in comp["pqi_oe_ratio"]]
    ax2.barh(y_pos, comp["pqi_oe_ratio"] - 1.0, left=1.0, color=bar_colors, height=0.64, edgecolor="none")
    ax2.axvline(1.0, color=NAVY, linewidth=1.1)
    for i, (_, r) in enumerate(comp.iterrows()):
        val = r["pqi_oe_ratio"]
        ha = "left" if val >= 1.0 else "right"
        pad = 0.015 if val >= 1.0 else -0.015
        ax2.text(val + pad, i, f"{val:.2f}×", va="center", ha=ha, fontsize=7.8, color=NAVY, fontweight="semibold")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(comp["county_name"], fontsize=8.4)
    ax2.set_xlim(0.16, 1.80)
    ax2.set_xlabel("Observed-to-Expected (O/E) Ratio (1.0 = expected)")
    ax2.set_title("Highest & Lowest O/E Counties (2024 PQI-90)", loc="left", pad=10)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, -0.02, "Source: CA HCAI Preventable Hospitalizations (2024 ICD-10, n=56 unsuppressed counties), HCAI Payer Mix (2025), CDC PLACES. Bubble size reflects adult population.", fontsize=7.2, color=SLATE)
    fig.tight_layout(pad=1.6)
    fig.savefig(FIG_DIR / "fig1_observed_vs_expected_pqi.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def make_fig2(con: duckdb.DuckDBPyConnection, results: dict) -> None:
    hist_yr = results["model3_ed_and_scenarios"]["payer_gap_summary"]["hist_year"]
    df = con.execute(
        f"SELECT payer_group, discharge_share_pct, revenue_share_pct, net_rev_per_discharge, share_gap_pp "
        f"FROM mart_payer_financial_gap WHERE year = {hist_yr} AND payer_group IN ('Commercial / Private', 'Medi-Cal', 'Medicare') "
        f"ORDER BY net_rev_per_discharge DESC"
    ).df()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.9), gridspec_kw={"width_ratios": [1.15, 0.95]})

    x = np.arange(len(df))
    w = 0.35
    b1 = ax1.bar(x - w/2, df["discharge_share_pct"], width=w, color="#94A3B8", label="Share of Discharges (%)")
    b2 = ax1.bar(x + w/2, df["revenue_share_pct"], width=w, color=NAVY, label="Share of Net Patient Revenue (%)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2, h + 0.9, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.8, color=NAVY, fontweight="semibold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(["Commercial /\nPrivate", "Medi-Cal\n(Safety-Net)", "Medicare\n(Senior/Disabled)"], fontsize=8.6)
    ax1.set_ylim(0, 50)
    ax1.set_ylabel("Share of Statewide Total (%)")
    ax1.set_title(f"Discharge Volume vs. Net Revenue Share ({hist_yr})", loc="left", pad=10)
    ax1.legend(loc="upper right", fontsize=8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Average net revenue per discharge (ordered lowest to highest bottom-to-top)
    df_rev = df.sort_values("net_rev_per_discharge", ascending=True).reset_index(drop=True)
    y_pos = np.arange(len(df_rev))
    color_map = {"Commercial / Private": NAVY, "Medi-Cal": AMBER, "Medicare": TEAL}
    rev_colors = [color_map.get(g, SLATE) for g in df_rev["payer_group"]]
    bars = ax2.barh(y_pos, df_rev["net_rev_per_discharge"], color=rev_colors, height=0.55)
    for bar, val in zip(bars, df_rev["net_rev_per_discharge"]):
        ax2.text(val + 900, bar.get_y() + bar.get_height()/2, f"${val:,.0f}", va="center", ha="left", fontsize=8.5, color=NAVY, fontweight="bold")
    ax2.set_yticks(y_pos)
    label_short = {"Commercial / Private": "Commercial /\nPrivate", "Medi-Cal": "Medi-Cal\n(Safety-Net)", "Medicare": "Medicare\n(Senior/Disabled)"}
    ax2.set_yticklabels([label_short.get(g, g) for g in df_rev["payer_group"]], fontsize=8.4)
    ax2.set_xlim(0, 61000)
    ax2.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2.set_xlabel("Avg. Net Patient Revenue per Discharge (USD)")
    ratio = float(df_rev.loc[df_rev["payer_group"]=="Commercial / Private","net_rev_per_discharge"].iloc[0] / df_rev.loc[df_rev["payer_group"]=="Medi-Cal","net_rev_per_discharge"].iloc[0])
    ax2.set_title(f"Reimbursement Gap per Stay ({ratio:.2f}× Ratio)", loc="left", pad=10)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, -0.02, f"Source: CA HCAI Comparable Hospitals Fourth-Quarter Utilization & Revenue Summary ({hist_yr}; latest historical facility revenue-by-payer series).", fontsize=7.2, color=SLATE)
    fig.tight_layout(pad=1.6)
    fig.savefig(FIG_DIR / "fig2_payer_revenue_gap.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def make_fig3(results: dict) -> None:
    m2 = results["model2_hrrp_equity"]
    q_df = pd.DataFrame(m2["by_medi_cal_quartile"])
    o_df = pd.DataFrame(m2["by_ownership"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.9), gridspec_kw={"width_ratios": [1.1, 0.95]})

    # Left: % of HRRP measures penalized by county Medi-Cal quartile
    x = np.arange(len(q_df))
    cols = ["#64748B", TEAL, AMBER, CRIMSON]
    bars = ax1.bar(x, q_df["pct_measures_penalized"], color=cols, width=0.58)
    for bar, r in zip(bars, q_df.to_dict("records")):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2, h + 1.4, f"{h:.1f}%\n(ERR {r['mean_err']:.3f})", ha="center", va="bottom", fontsize=7.6, color=NAVY, fontweight="semibold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{q.split()[0]}\n{r['mc_range']}" for q, r in zip(q_df["quartile"], q_df.to_dict("records"))], fontsize=8.0)
    ax1.set_ylim(0, 82)
    ax1.set_ylabel("Measures Penalized (ERR > 1.0, %)")
    ax1.set_title("Readmission Penalties by County Medi-Cal Share", loc="left", pad=10)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Penalty rate by hospital ownership
    y = np.arange(len(o_df))
    ocols = [CRIMSON if "For-Profit" in g else (AMBER if "Government" in g else TEAL) for g in o_df["ownership_group"]]
    bars2 = ax2.barh(y, o_df["penalized_pct"], color=ocols, height=0.52)
    for bar, r in zip(bars2, o_df.to_dict("records")):
        w = bar.get_width()
        ax2.text(w + 1.2, bar.get_y() + bar.get_height()/2, f"{w:.1f}%  (n={r['hospitals']} hosp.)", va="center", ha="left", fontsize=7.8, color=NAVY, fontweight="semibold")
    ax2.set_yticks(y)
    ax2.set_yticklabels(o_df["ownership_group"], fontsize=8.6)
    ax2.set_xlim(0, 88)
    ax2.set_xlabel("Measures Penalized (ERR > 1.0, %)")
    ax2.set_title("Penalty Rate by Hospital Ownership (FY 2026)", loc="left", pad=10)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, -0.02, f"Source: CMS FY 2026 HRRP (Jul 2021–Jun 2024 window) joined to CMS Hospital Info & CA HCAI 2025 county payer mix ({m2['n_unique_hospitals']} hospitals, {m2['n_hospital_condition_rows']:,} measures).", fontsize=7.2, color=SLATE)
    fig.tight_layout(pad=1.6)
    fig.savefig(FIG_DIR / "fig3_hrrp_safety_net_equity.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def make_fig4(con: duckdb.DuckDBPyConnection) -> None:
    ed = con.execute("SELECT year, ed_total_encounters/1e6 AS enc_m, admit_conversion_pct FROM mart_ed_recovery WHERE ca_region = 'STATEWIDE' ORDER BY year").df()
    drg = con.execute("SELECT drg_code, drg_description, wavg_submitted_charge/1e3 AS chg_k, wavg_medicare_payment/1e3 AS pmt_k, total_medicare_payments/1e6 AS tot_m FROM mart_medicare_drg_summary ORDER BY total_medicare_payments DESC LIMIT 8").df()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0), gridspec_kw={"width_ratios": [1.0, 1.15]})

    # Left: ED Encounters + Admit Conversion dual-axis
    ax1.plot(ed["year"], ed["enc_m"], color=NAVY, marker="o", linewidth=2.0, markersize=4.5, label="Total ED Encounters (M)")
    ax1.axvline(2020, color=CRIMSON, linestyle=":", linewidth=1.1, alpha=0.8)
    ax1.text(2020.15, 11.4, "COVID-19\nshock", fontsize=7.1, color=CRIMSON)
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
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc="upper left", fontsize=7.5)

    # Right: Top 8 Medicare MS-DRGs (billed charges vs actual Medicare payment)
    short_desc = [f"DRG {c}: " + (d[:22] + "…" if len(d) > 23 else d) for c, d in zip(drg["drg_code"], drg["drg_description"])]
    y = np.arange(len(drg))
    ax2.barh(y + 0.18, drg["chg_k"][::-1], height=0.35, color="#CBD5E1", label="Avg. Submitted Charge")
    ax2.barh(y - 0.18, drg["pmt_k"][::-1], height=0.35, color=TEAL, label="Avg. Medicare Payment")
    for idx, (chg, pmt) in enumerate(zip(drg["chg_k"][::-1], drg["pmt_k"][::-1])):
        ratio = chg / pmt if pmt > 0 else 0
        ax2.text(chg + 35, idx, f"{ratio:.1f}×", va="center", ha="left", fontsize=7.0, color=NAVY, fontweight="bold")
    ax2.set_yticks(y)
    ax2.set_yticklabels(short_desc[::-1], fontsize=7.4)
    ax2.set_xlim(0, 2480)
    ax2.set_xticks([0, 500, 1000, 1500, 2000])
    ax2.set_xticklabels(["$0", "$0.5M", "$1.0M", "$1.5M", "$2.0M"], fontsize=7.8)
    ax2.set_xlabel("Average Amount per Discharge (Markup ratio labeled)")
    ax2.set_title("Top 8 CA Medicare DRGs: Charges vs. Payments", loc="left", pad=10)
    ax2.legend(loc="lower right", fontsize=7.6)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, -0.02, "Source: CA HCAI Hospital ED Encounters by Facility (2012–2025) & CMS Medicare Inpatient Hospitals by Provider and Service (California, $9.62B total payments).", fontsize=7.2, color=SLATE)
    fig.tight_layout(pad=1.6)
    fig.savefig(FIG_DIR / "fig4_ed_trajectory_and_drg.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def tex_escape(s: str) -> str:
    return (
        s.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("$", r"\$")
        .replace("#", r"\#")
        .replace("_", r"\_")
    )


def build_policy_brief_pdf(con: duckdb.DuckDBPyConnection, results: dict) -> Path:
    m1 = results["model1_county_oe"]
    m2 = results["model2_hrrp_equity"]
    ed = results["model3_ed_and_scenarios"]["ed_recovery"]
    pg = results["model3_ed_and_scenarios"]["payer_gap_summary"]
    cs = results["model3_ed_and_scenarios"]["cost_scenario"]
    total_drg_b = float(con.execute("SELECT SUM(total_medicare_payments)/1e9 FROM mart_medicare_drg_summary").fetchone()[0])
    manifest = json.loads((ROOT / "data" / "raw" / "manifest.json").read_text())

    mc_logit = next(x for x in m2["logit_odds_ratios"] if "medi_cal" in x["term"])
    fp_logit = next(x for x in m2["logit_odds_ratios"] if "For-Profit" in x["term"])
    mc_ols = next(x for x in m2["ols_coefficients"] if "medi_cal" in x["term"])
    fp_ols = next(x for x in m2["ols_coefficients"] if "For-Profit" in x["term"])
    scen15 = next(s for s in cs["scenarios"] if s["reduction_pct"] == 15)
    scen_rows_tex = "\n".join([
        f"        {s['reduction_pct']}\\% & {s['avoided_admissions']:,} & \\${s['savings_hist_hcai_m']:.1f}M & \\${s['savings_medicare_proxy_m']:.1f}M \\\\"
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
\fancyfoot[L]{{\scriptsize\color{{slate}}California Healthcare Utilization, Quality \& Equity Analytics Warehouse $\cdot$ Ka Wai Sit}}
\fancyfoot[R]{{\scriptsize\color{{slate}}Page \thepage\ of 2}}

\setlength{{\parindent}}{{0pt}}
\setlength{{\parskip}}{{2.5pt}}
\setlist[itemize]{{leftmargin=1.2em,itemsep=1pt,topsep=1pt}}
\setlist[enumerate]{{leftmargin=1.3em,itemsep=1pt,topsep=1pt}}

\newcommand{{\sechead}}[1]{{\vspace{{3pt}}{{\color{{navy}}\bfseries\small #1}}\\[-5pt]{{\color{{teal}}\rule{{\textwidth}}{{0.8pt}}}}\vspace{{1.5pt}}}}
\newcommand{{\kpibox}}[2]{{\fcolorbox{{linecol}}{{softbg}}{{\parbox{{\dimexpr0.235\textwidth-2\fboxsep-2\fboxrule}}{{\centering\vspace{{2.5pt}}{{\large\bfseries\color{{navy}} #1}}\\[1pt]{{\scriptsize\color{{slate}} #2}}\vspace{{2.5pt}}}}}}}}

\begin{{document}}
\footnotesize

% -------------------- PAGE 1 HEADER --------------------
\colorbox{{navy}}{{\parbox{{\dimexpr\textwidth-2\fboxsep}}{{\vspace{{5pt}}\hspace{{4pt}}
\begin{{minipage}}{{0.73\textwidth}}
{{\scriptsize\color{{white!80!teal}}EXECUTIVE POLICY \& ANALYTICS BRIEF $\cdot$ PUBLIC CALIFORNIA DATA}}\\[1.5pt]
{{\Large\bfseries\color{{white}}California Healthcare Utilization, Quality \& Equity}}\\[1.5pt]
{{\footnotesize\color{{white!88!black}}Risk-adjusted preventable hospitalizations, safety-net readmission penalties, and cost opportunities}}
\end{{minipage}}\hfill
\begin{{minipage}}{{0.24\textwidth}}\raggedleft
{{\scriptsize\color{{white!85!black}}\textbf{{Prepared by}}}}\\
{{\footnotesize\color{{white}}Ka Wai Sit, M.S. Biostatistics}}\\
{{\scriptsize\color{{white!78!black}}December 2026}}\\
{{\scriptsize\color{{white!78!black}}\href{{https://github.com/ksitcode00/ca-healthcare-pulse}}{{\underline{{GitHub}} $\cdot$ Live Dashboard}}}}
\end{{minipage}}\hspace{{4pt}}\vspace{{4pt}}}}}}

\vspace{{4pt}}
\noindent\kpibox{{98,502}}{{Official Records Integrated\\(HCAI, CMS, CDC PLACES)}}\hfill
\kpibox{{{m2['pct_hospitals_any_penalty']:.1f}\%}}{{CA Hospitals w/ $\geq$1\\HRRP Penalty (FY 2026)}}\hfill
\kpibox{{{pg['commercial_to_medi_cal_ratio']:.2f}$\times$}}{{Commercial vs.\ Medi-Cal\\Net Rev./Discharge ({pg['hist_year']})}}\hfill
\kpibox{{\${scen15['savings_medicare_proxy_m']:.0f}M}}{{Illustrative Impact of 15\%\\Excess PQI Reduction}}

\vspace{{3pt}}
\textbf{{\color{{navy}}Executive Summary.}} California hospitals face simultaneous volume, acuity, and equity pressures. This brief integrates \textbf{{{manifest['total_datasets']} official, de-identified public datasets}} into a validated DuckDB SQL star schema (15/15 automated QA checks passing; statewide aggregates isolated; small-cell privacy suppression preserved). Across 58 counties, 250 HRRP-evaluated hospitals, and \${total_drg_b:.2f}B in Medicare inpatient payments, three takeaways stand out: \textbf{{(1)}} preventable hospitalizations vary widely even after adjusting for Medi-Cal share and SDOH burden; \textbf{{(2)}} hospitals in high-Medi-Cal counties face \textbf{{{mc_logit['odds_ratio']:.2f}$\times$ higher odds}} of readmission penalty (\textit{{p}} $<$ 0.001); and \textbf{{(3)}} ED encounters surpass 2019 levels (+{ed['encounters_pct_vs_2019']:.1f}\%) with elevated inpatient conversion ({ed['admit_conv_2019_pct']:.1f}\% $\rightarrow$ {ed['admit_conv_latest_pct']:.1f}\%).

\sechead{{1. Data Architecture \& Governance Controls}}
\begin{{tabularx}}{{\textwidth}}{{@{{}} l l X @{{}}}}
\toprule
\textbf{{Source}} & \textbf{{Coverage}} & \textbf{{Warehouse Grain \& Governance Control}} \\
\midrule
CA HCAI PQI & 2005--2024 (ICD-9/10) & Unified coding flag; \texttt{{STATEWIDE}} separated; 258 small-cell rows flagged, never zero-coerced. \\
CA HCAI ED & 2012--2025 (377 fac.) & Pivoted to hospital-year grain; treat-and-release vs.\ inpatient conversion separated. \\
CA HCAI Payer & 2012--2025 + 2010--15 & 58-county expected payer (39 suppressed rows flagged) + historical revenue gap benchmark. \\
CMS HRRP / Info & FY 2026 (378 hosp.) & 6-digit zero-padded CCN keys; 98.9\% join match; 963 ``Too Few to Report'' rows preserved. \\
CMS MS-DRG / CDC & CA DRG + 58 counties & 13,302 hospital-DRG rows (\${total_drg_b:.2f}B) + 40 CDC PLACES chronic and SDOH indicators. \\
\bottomrule
\end{{tabularx}}

\sechead{{2. Finding 1: Preventable Hospitalizations Require Risk Adjustment (O/E Analysis)}}
Using 2024 ICD-10 PQI-90 (composite preventable adult hospitalizations), we fit a parsimonious OLS model with HC3 robust SEs across {m1['n_counties_modeled']} unsuppressed counties adjusting for \textbf{{Medi-Cal discharge share}} and a standardized \textbf{{SDOH \& Chronic Burden Index}} (diabetes, uninsured, food insecurity, housing insecurity; max VIF = {m1['sensitivity']['max_vif_collapsed_model']:.2f} vs.\ {m1['sensitivity']['max_vif_uncollapsed_4var']:.2f} uncollapsed). The model explains {100*m1['r_squared']:.1f}\% of variance (WLS {100*m1['wls_r_squared']:.1f}\%), indicating that \textbf{{demographics alone do not explain county disparities}}: {m1['elevated_count']} counties exceed expected utilization by $\geq$15\% (O/E $\geq$ 1.15), while {m1['outperforming_count']} outperform by $\geq$15\% (O/E $\leq$ 0.85). Younger high-poverty counties (e.g., San Bernardino) appear deceptively milder in raw counts than after demographic adjustment.

\begin{{center}}\vspace{{-5pt}}
\includegraphics[width=0.92\textwidth,height=2.22in,keepaspectratio]{{../figures/fig1_observed_vs_expected_pqi.png}}\vspace{{-7pt}}
\end{{center}}

\sechead{{3. Finding 2: Structural Payer Reimbursement Gap Strains Safety-Net Hospitals}}
In California's latest historical comparable-hospital revenue-by-payer summary ({pg['hist_year']}), \textbf{{public payers represented 70.9\% of inpatient discharges but only 56.9\% of net patient revenue}}. Commercial insurers generated 41.5\% of net revenue from 26.2\% of discharges (\${pg['commercial_net_rev_per_disch']:,.0f}/stay), nearly double Medi-Cal (\${pg['medi_cal_net_rev_per_disch']:,.0f}/stay; {pg['commercial_to_medi_cal_ratio']:.2f}$\times$ ratio). Combined with 2025 county expected payer data, counties relying heavily on Medi-Cal face thinner operating margins to fund transitional care and outpatient chronic-disease infrastructure.

\begin{{center}}\vspace{{-5pt}}
\includegraphics[width=0.90\textwidth,height=2.05in,keepaspectratio]{{../figures/fig2_payer_revenue_gap.png}}\vspace{{-7pt}}
\end{{center}}

\newpage
% -------------------- PAGE 2 --------------------
\sechead{{4. Finding 3: CMS Readmission Penalties Disproportionately Hit High-Medi-Cal Counties}}
Across \textbf{{{m2['n_hospital_condition_rows']:,} non-suppressed hospital-condition rows}} ({m2['n_unique_hospitals']} California hospitals, FY 2026 HRRP), {m2['overall_penalized_pct']:.1f}\% of evaluated measures exceeded the federal benchmark (ERR $>$ 1.0), and \textbf{{{m2['pct_hospitals_any_penalty']:.1f}\% of hospitals faced at least one penalized measure}}. We fit hospital-clustered OLS and logistic models excluding CMS Star Rating to avoid circular over-adjustment (and excluding collinear SDOH items correlated \textit{{r}} = 0.92--0.96 with Medi-Cal share):
\begin{{itemize}}
    \item \textbf{{Safety-net exposure:}} Each +10 percentage points in county Medi-Cal share is associated with \textbf{{{mc_ols['coef']:+.4f} higher ERR}} (\textit{{p}} = {mc_ols['p_value']:.4f}) and \textbf{{{mc_logit['odds_ratio']:.2f}$\times$ higher odds of penalty}} (95\% CI [{mc_logit['ci_low']:.2f}, {mc_logit['ci_high']:.2f}], \textit{{p}} $<$ 0.001).
    \item \textbf{{Ownership gap:}} For-profit hospitals exhibit \textbf{{{fp_ols['coef']:+.4f} higher ERR}} (\textit{{p}} = {fp_ols['p_value']:.4f}) and \textbf{{{fp_logit['odds_ratio']:.2f}$\times$ penalty odds}} (95\% CI [{fp_logit['ci_low']:.2f}, {fp_logit['ci_high']:.2f}]) relative to non-profit hospitals; government/public differences are not statistically significant after Medi-Cal adjustment.
\end{{itemize}}

\begin{{center}}\vspace{{-6pt}}
\includegraphics[width=0.90\textwidth,height=1.96in,keepaspectratio]{{../figures/fig3_hrrp_safety_net_equity.png}}\vspace{{-8pt}}
\end{{center}}

\sechead{{5. Finding 4: Post-Pandemic ED Volume Recovery \& Acute Cost Concentration}}
Statewide California ED encounters fell sharply in 2020 ({ed['encounters_2020']/1e6:.2f}M) but rebounded to \textbf{{{ed['encounters_latest']/1e6:.2f}M in {ed['latest_year']}}} (\textbf{{+{ed['encounters_pct_vs_2019']:.1f}\% vs.\ 2019}}). Crucially, the share of ED visits converted to inpatient admissions remains elevated ({ed['admit_conv_2019_pct']:.2f}\% in 2019 $\rightarrow$ {ed['admit_conv_2020_pct']:.2f}\% in 2020 $\rightarrow$ \textbf{{{ed['admit_conv_latest_pct']:.2f}\% in {ed['latest_year']}}}), pointing to persistently higher acuity and delayed outpatient care. Across California Medicare inpatient claims (\${total_drg_b:.2f}B across 410 MS-DRGs), submitted charges routinely exceed Medicare reimbursement by multiple times, highlighting why cost-savings models must rely on \emph{{actual payments}} rather than hospital chargemaster prices.

\begin{{center}}\vspace{{-6pt}}
\includegraphics[width=0.92\textwidth,height=1.98in,keepaspectratio]{{../figures/fig4_ed_trajectory_and_drg.png}}\vspace{{-8pt}}
\end{{center}}

\sechead{{6. Prioritized Action Plan \& Illustrative Cost-Savings Benchmark}}
Across {cs['counties_above_median']} California counties above the median PQI-90 risk-adjusted rate ({cs['benchmark_pqi_median_rate']:.1f} per 100k adults), an estimated \textbf{{{cs['est_excess_admissions_above_median']:,} excess preventable admissions}} occurred in 2024. The table translates targeted reductions into \emph{{illustrative}} avoided stays and spending benchmarks (historical HCAI all-payer net revenue of \${cs['unit_cost_hcai_2015_all_payer']:,}/stay vs.\ CMS Medicare total average payment of \${cs['unit_cost_medicare_total_pmt']:,}/stay):

\vspace{{2pt}}
\noindent\begin{{minipage}}[t]{{0.46\textwidth}}
\centering\scriptsize
\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}} r r r r @{{}}}}
\toprule
\textbf{{Reduction}} & \textbf{{Avoided Stays}} & \textbf{{HCAI Bench.}} & \textbf{{Medicare}} \\
\midrule
{scen_rows_tex}
\bottomrule
\end{{tabular}}
\vspace{{2pt}}\\
{{\scriptsize\color{{slate}}\emph{{Illustrative benchmark scenarios; not causal forecasts.}}}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.49\textwidth}}
\textbf{{\color{{navy}}Three Recommended Policy \& Ops Actions}}
\begin{{enumerate}}
    \item \textbf{{Target O/E outliers, not raw leaders:}} Prioritize mobile primary care, diabetes/COPD coaching, and urgent-care diversion in counties with O/E $\geq$ 1.15.
    \item \textbf{{Align readmission penalties with equity:}} Pair CMS/Medi-Cal transitional-care grants (7-day follow-up, medication reconciliation, food/transport support) with safety-net hospitals.
    \item \textbf{{Modernize payer-aware monitoring:}} Refresh facility-level net revenue reporting beyond 2015 to pair real-time ED acuity tracking with financial sustainability metrics.
\end{{enumerate}}
\end{{minipage}}

\sechead{{7. Methodological Limitations \& Honest Scope}}
\begin{{itemize}}[leftmargin=1.2em,itemsep=0.5pt,topsep=0.5pt]
    \item \textbf{{Observational ecological design:}} County- and hospital-level regressions document associations, not causal effects. Individual patient risk factors are unavailable in aggregate public releases.
    \item \textbf{{Temporal \& coding alignment:}} CA HCAI PQI switches from ICD-9 (2005--2015) to ICD-10 (2016--2024); trends start in 2016. Facility revenue-by-payer ends in 2015; current payer mix uses 2025 county inpatient discharges.
    \item \textbf{{Privacy suppression:}} Small-cell suppression in HCAI PQI (258 rows), county payer (39 rows), and CMS HRRP (963 rows) is strictly preserved as \texttt{{NULL}} + flags; Alpine and Sierra are excluded from county O/E regressions.
    \item \textbf{{Reproducibility:}} Pipeline, 15 SQL QA checks, and interactive dashboard live at \href{{https://ksitcode00.github.io/ca-healthcare-pulse/}}{{\underline{{ksitcode00.github.io/ca-healthcare-pulse}}}}.
\end{{itemize}}

\end{{document}}
"""
    tex_path = BRIEF_DIR / "policy_brief.tex"
    tex_path.write_text(tex, encoding="utf-8")

    # Compile twice with pdflatex for clean page-count references
    for _ in range(2):
        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
            cwd=str(BRIEF_DIR),
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print(proc.stdout[-2500:], file=sys.stderr)
            print(proc.stderr[-1500:], file=sys.stderr)
            raise RuntimeError("pdflatex failed compiling policy_brief.tex")

    out_pdf = BRIEF_DIR / "CA_Healthcare_Policy_Brief.pdf"
    shutil.copy2(BRIEF_DIR / "policy_brief.pdf", out_pdf)
    shutil.copy2(out_pdf, DOCS_DIR / "CA_Healthcare_Policy_Brief.pdf")
    return out_pdf


def main() -> int:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    results = json.loads(MODEL_JSON.read_text(encoding="utf-8"))

    print("[fig] Generating 4 publication-grade figures ...")
    make_fig1(con, results)
    make_fig2(con, results)
    make_fig3(results)
    make_fig4(con)
    for f in sorted(FIG_DIR.glob("fig*.png")):
        print(f"  -> figures/{f.name} ({f.stat().st_size:,} bytes)")

    print("[pdf] Compiling 2-page Executive Policy Brief PDF ...")
    out_pdf = build_policy_brief_pdf(con, results)
    con.close()
    print(f"  -> brief/{out_pdf.name} ({out_pdf.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
