(() => {
  "use strict";

  let DATA = null;
  let GEO = null;
  let LANG = "en";
  let MAP_METRIC = "eb_oe_ratio";
  let SELECTED_COUNTY = "San Bernardino";
  let ACTIVE_STORY = "butte_vs_sb";
  let TAB3_RIGHT_MODE = "margin";
  let ACTIVE_SQL_ID = null;
  let HOSP_PAGE = 1;
  const HOSP_PAGE_SIZE = 12;
  const charts = {};

  const I18N = {
    en: {
      brand_title: "California Healthcare Pulse",
      brand_sub: "Official HCAI, CMS & CDC Public Data",
      btn_glossary: "Plain-Language Guide",
      btn_tableau: "Tableau Public",
      btn_pdf: "2-Page Policy Brief (PDF)",
      btn_dbt_docs: "Open Interactive dbt Lineage",
      btn_github: "GitHub & SQL",
      hero_title: "Where should California invest to reduce preventable hospitalizations and readmission penalties?",
      meta_records_lbl: "Official records",
      meta_crosswalk_lbl: "OSHPD↔CCN crosswalk",
      meta_qa_lbl: "SQL QA checks",
      meta_dbt_lbl: "dbt-duckdb tests",
      meta_refresh_lbl: "Last data refresh",
      glossary_title: "Plain-Language Metric Guide",
      glossary_desc: "Quick definitions for healthcare and government terms used across this dashboard.",
      kpi1_lbl: "Statewide Preventable Rate",
      kpi2_lbl: "CA Hospitals w/ ≥1 Penalty",
      kpi3_lbl: "2024 Public Disch. vs. Rev.",
      kpi4_lbl: "15% Reduction Benchmark",
      tab_overview: "Overview & California Map",
      tab_preventable: "Preventable Care & Net-ROI",
      tab_hospitals: "Hospitals & 2024 Financials",
      tab_ed: "ED Recovery & Medicare Costs",
      tab_sql: "SQL Playground, dbt & QA",
      preset_label: "30-Second Story Presets:",
      story1_btn: "Butte vs. San Bernardino",
      story2_btn: "UCSF vs. Zuckerberg SF General",
      story3_btn: "Bay Area vs. Central Valley",
      map_title: "California 58-County Explorer",
      map_desc: "Switch metrics, jump to a county, or click the map directly.",
      metric_eb: "EB O/E",
      metric_pqi: "PQI-90",
      metric_medical: "Medi-Cal %",
      metric_phys: "Physicians",
      metric_uninsured: "Uninsured %",
      det_pqi_lbl: "Risk-Adj. PQI-90 (/100k)",
      det_oe_lbl: "EB-Shrunk O/E (Raw)",
      det_mc_lbl: "Medi-Cal Discharge Share",
      det_phys_lbl: "Physicians / 100k",
      det_pen_lbl: "HRRP Measures Penalized",
      det_margin_lbl: "Avg. 2024 Hosp. Margin",
      det_note: "ICD-10 trend (2016–2024). Suppressed small-population counties (Alpine, Sierra) remain gray and are never coerced to zero.",
      spotlight_title: "Counties Far Above vs. Far Below Peer Expectations (EB-Shrunk O/E)",
      tbl_elevated: "Highest Above Expected (EB O/E ≥ 1.15)",
      tbl_outperform: "Strongest Outperformers (EB O/E ≤ 0.85)",
      funnel_title: "Empirical Bayes Funnel Plot (2024 PQI-90)",
      funnel_desc: "Separates true large-population outliers from noisy small rural counties.",
      pqi_trend_title: "Statewide Preventable Hospitalizations (ICD-10)",
      pqi_trend_desc: "Starts in 2016 to avoid the artificial ICD-9 to ICD-10 coding break.",
      sim_title: "What-If Policy Net-ROI Simulator",
      sim_scope_lbl: "Target geography / tier",
      sim_red_lbl: "Excess PQI reduction",
      sim_cost_lbl: "Program cost / case",
      sim_avoided_lbl: "Avoided stays / yr",
      sim_prog_lbl: "Program investment",
      sim_net_lbl: "Net fiscal savings",
      sim_roi_lbl: "Illustrative ROI",
      sim_note: "Illustrative budget planning model only — not causal ROI forecasts. Assumes avoided admissions scale linearly with program spending.",
      did_title: "2016–2024 Longitudinal Panel (High vs. Low Medi-Cal)",
      m1_tbl_title: "Model 1A (2024 O/E) & 1B (MixedLM / DiD)",
      payer24_title: "2024 Comparable Hospitals: Volume vs. Net Revenue",
      margin_title: "2024 Operating Margin & Medi-Cal Trend (2012–2025)",
      margin_desc: "Half of California's highest-Medi-Cal hospitals operated at a loss in 2024.",
      btn_margin: "2024 Margin",
      btn_unwinding: "Medi-Cal Trend",
      hrrp_q_title: "HRRP Penalties by Hospital's Own 2024 Medi-Cal %",
      m2_tbl_title: "Model 2: Hospital-Level Equity (Clustered SEs)",
      m2_tbl_desc: "Uses each hospital's own 2024 Medi-Cal share via 100%-matched official crosswalk.",
      hosp_explorer_title: "California Hospital Readmission & Margin Explorer",
      ed_chart_title: "ED Encounters & Admission Conversion (2012–2025)",
      ed_chart_desc: "Visits rebounded past 2019 while inpatient admission share remains elevated.",
      drg_chart_title: "Top California Medicare DRGs: Charges vs. Payments",
      drg_chart_desc: "Billed chargemaster prices are multiple times actual Medicare payments.",
      drg_tbl_title: "Top 15 California Inpatient MS-DRGs by Total Medicare Spend",
      play_title: "Interactive Business SQL Query Explorer",
      play_desc: "Pick a real healthcare or government business question to inspect the exact DuckDB SQL and its live warehouse output.",
      dbt_title: "dbt-duckdb Project Lineage & Automated Tests",
      qa_tbl_title: "Automated SQL Data Quality & Privacy Audit",
      qa_tbl_desc: "Generated from sql/04_data_quality_checks.sql.",
      wh_tbl_title: "Star-Schema Table Inventory",
      wh_tbl_desc: "Row counts across dimensions, facts, marts, and audit tables.",
      footer_by: "Built by Ka Wai Sit, M.S. Biostatistics",
      footer_portfolio: "Analytics Portfolio",
      footer_note: "Public, de-identified data only (CA HCAI, CMS, CDC PLACES). Observational associations are not causal effects.",
      prev: "Prev",
      next: "Next",
      search_ph: "Search hospital, city, or county...",
      all_cond: "All Conditions",
      all_own: "All Ownership Types",
      all_stat: "All Statuses",
      pen_yes: "Penalized (ERR > 1.0)",
      pen_no: "At/Below Benchmark (≤ 1.0)",
      jump_ph: "Jump to county...",
      th_county: "County",
      th_obs: "Observed",
      th_exp: "Expected",
      th_eb: "EB O/E",
      th_phys: "Phys./100k",
      th_predictor: "Predictor",
      th_coef: "Coef / Shift",
      th_ci: "95% CI",
      th_p: "p-value",
      th_or: "Odds Ratio",
      th_hosp: "Hospital",
      th_own: "Ownership",
      th_cond: "Condition",
      th_mc24: "2024 MC%",
      th_margin: "2024 Margin",
      th_err: "ERR",
      th_status: "Status",
      th_rank: "Rank",
      th_drg: "MS-DRG",
      th_disch: "Discharges",
      th_spend: "Total Medicare",
      th_charge: "Avg. Charge",
      th_pmt: "Avg. Pay",
      th_markup: "Markup",
      th_id: "ID",
      th_cat: "Category",
      th_check: "Audit Check",
      th_obsval: "Observed",
      th_expval: "Expected",
      th_table: "Table",
      th_layer: "Layer",
      th_rows: "Rows",
      th_model: "dbt Model",
      th_upstream: "Upstream Lineage",
      status_pen: "Penalized",
      status_ok: "At/Below",
      status_above: "Above Expected",
      status_out: "Outperforming",
      status_peer: "In Line w/ Peers",
      status_supp: "Suppressed",
    },
    zh: {
      brand_title: "加州医疗利用率、质量与公平性分析平台",
      brand_sub: "官方 HCAI、CMS 与 CDC 公开数据",
      btn_glossary: "术语通俗指南",
      btn_tableau: "Tableau Public",
      btn_pdf: "2页政策简报 (PDF)",
      btn_dbt_docs: "打开交互式 dbt 血缘图",
      btn_github: "GitHub 与 SQL",
      hero_title: "加州应把资源投向哪里，才能有效减少可预防住院与再入院罚款？",
      meta_records_lbl: "官方数据总行数",
      meta_crosswalk_lbl: "OSHPD↔CCN 医院匹配",
      meta_qa_lbl: "SQL 质检项",
      meta_dbt_lbl: "dbt-duckdb 测试",
      meta_refresh_lbl: "数据更新时间",
      glossary_title: "核心指标通俗指南",
      glossary_desc: "帮助非医疗背景的招聘经理与政策读者在 10 秒内看懂关键术语。",
      kpi1_lbl: "加州可预防住院率",
      kpi2_lbl: "存在 ≥1 项罚款的加州医院",
      kpi3_lbl: "2024 公共医保量 vs. 收入",
      kpi4_lbl: "15% 压降情景测算",
      tab_overview: "总览与加州地图",
      tab_preventable: "可预防住院与净 ROI",
      tab_hospitals: "医院罚款与 2024 财务",
      tab_ed: "急诊恢复与 Medicare 成本",
      tab_sql: "SQL 演练、dbt 与质检",
      preset_label: "30 秒故事一键对比：",
      story1_btn: "Butte vs. San Bernardino",
      story2_btn: "UCSF vs. 旧金山总医院",
      story3_btn: "湾区 vs. 中央谷地",
      map_title: "加州 58 县交互式地图",
      map_desc: "切换指标、快速跳转任意县，或直接点击地图。",
      metric_eb: "EB O/E",
      metric_pqi: "PQI-90",
      metric_medical: "Medi-Cal %",
      metric_phys: "医生密度",
      metric_uninsured: "无医保率",
      det_pqi_lbl: "风险调整 PQI-90 (/10万)",
      det_oe_lbl: "EB 收缩 O/E (原始)",
      det_mc_lbl: "Medi-Cal 住院占比",
      det_phys_lbl: "每 10 万人医生数",
      det_pen_lbl: "HRRP 超标被罚比例",
      det_margin_lbl: "2024 医院平均利润率",
      det_note: "ICD-10 趋势 (2016–2024)。小样本隐私屏蔽县（Alpine、Sierra）保持灰色，绝不补零。",
      spotlight_title: "显著高于 vs. 显著低于预期基准的县 (EB 收缩 O/E)",
      tbl_elevated: "显著高于预期 (EB O/E ≥ 1.15)",
      tbl_outperform: "显著优于预期 (EB O/E ≤ 0.85)",
      funnel_title: "经验贝叶斯漏斗图 (2024 PQI-90)",
      funnel_desc: "区分真正的大人口异常县与小农村县的随机波动噪声。",
      pqi_trend_title: "加州可预防住院趋势 (ICD-10)",
      pqi_trend_desc: "从 2016 年起算，避免 ICD-9 切换至 ICD-10 导致的人为断层。",
      sim_title: "政策减负与净 ROI 模拟器",
      sim_scope_lbl: "目标区域 / 县分组",
      sim_red_lbl: "超额 PQI 压降比例",
      sim_cost_lbl: "单例门诊干预成本",
      sim_avoided_lbl: "每年可避免住院",
      sim_prog_lbl: "项目干预总投入",
      sim_net_lbl: "净财政节省",
      sim_roi_lbl: "参考回报倍数",
      sim_note: "仅为预算规划参考情景，非因果 ROI 预测；假设避免的住院量与干预投入呈线性关系。",
      did_title: "2016–2024 纵向面板（高 vs. 低 Medi-Cal 县）",
      m1_tbl_title: "模型 1A (2024 O/E) 与 1B (MixedLM / DiD)",
      payer24_title: "2024 可比医院：住院量占比 vs. 净收入占比",
      margin_title: "2024 运营利润率与 Medi-Cal 趋势 (2012–2025)",
      margin_desc: "2024 年 Medi-Cal 占比最高四分位医院中，整整一半处于运营亏损。",
      btn_margin: "2024 利润率",
      btn_unwinding: "Medi-Cal 走势",
      hrrp_q_title: "按医院自身 2024 Medi-Cal 占比的 HRRP 罚款率",
      m2_tbl_title: "模型 2：医院级公平性回归（聚类稳健标准误）",
      m2_tbl_desc: "通过 100% 匹配官方对照表使用每家医院自身的 2024 Medi-Cal 占比。",
      hosp_explorer_title: "加州医院再入院与利润率检索表",
      ed_chart_title: "加州急诊就诊量与转住院率 (2012–2025)",
      ed_chart_desc: "急诊总量已超过 2019 年水平，且转住院比例仍处于高位。",
      drg_chart_title: "加州前大 Medicare DRG：账单标价 vs. 实际支付",
      drg_chart_desc: "医院提交的标价通常是 Medicare 实际支付额的数倍。",
      drg_tbl_title: "加州 Medicare 住院总支出前 15 大 MS-DRG",
      play_title: "交互式业务 SQL 查询浏览器",
      play_desc: "点击任意真实医疗或政府业务问题，查看 DuckDB SQL 语句与实时数仓查询结果。",
      dbt_title: "dbt-duckdb 数据血缘与自动化测试",
      qa_tbl_title: "自动 SQL 数据质量与隐私屏蔽审计表",
      qa_tbl_desc: "直接来自 sql/04_data_quality_checks.sql。",
      wh_tbl_title: "星型数仓表清单与行数",
      wh_tbl_desc: "覆盖维表、事实表、分析集市与审计结果表。",
      footer_by: "作者：Ka Wai Sit（UCSD 生物统计硕士）",
      footer_portfolio: "分析作品集",
      footer_note: "仅使用公开脱敏数据（CA HCAI、CMS、CDC PLACES）。观察性关联不代表因果效应。",
      prev: "上一页",
      next: "下一页",
      search_ph: "搜索医院、城市或县...",
      all_cond: "全部病种",
      all_own: "全部所有权类型",
      all_stat: "全部状态",
      pen_yes: "超标被罚 (ERR > 1.0)",
      pen_no: "达标/低于基准 (≤ 1.0)",
      jump_ph: "快速跳转至县...",
      th_county: "县",
      th_obs: "实际值",
      th_exp: "预期值",
      th_eb: "EB O/E",
      th_phys: "医生/10万",
      th_predictor: "变量",
      th_coef: "系数 / 变化",
      th_ci: "95% 置信区间",
      th_p: "p 值",
      th_or: "优势比 OR",
      th_hosp: "医院名称",
      th_own: "所有权",
      th_cond: "病种",
      th_mc24: "2024 MC%",
      th_margin: "2024 利润率",
      th_err: "ERR",
      th_status: "状态",
      th_rank: "排名",
      th_drg: "MS-DRG 编码",
      th_disch: "住院人次",
      th_spend: "Medicare 总支出",
      th_charge: "平均标价",
      th_pmt: "平均支付",
      th_markup: "溢价倍数",
      th_id: "编号",
      th_cat: "类别",
      th_check: "审计项",
      th_obsval: "实测值",
      th_expval: "期望值",
      th_table: "表名",
      th_layer: "层级",
      th_rows: "行数",
      th_model: "dbt 模型",
      th_upstream: "上游血缘",
      status_pen: "超标",
      status_ok: "达标",
      status_above: "高于预期",
      status_out: "优于预期",
      status_peer: "符合预期",
      status_supp: "小样本屏蔽",
    }
  };

  const GLOSSARY = [
    { term: "PQI-90", en: "Adult hospital stays (diabetes, HF, COPD, pneumonia) that timely outpatient care may prevent.", zh: "可预防住院综合指标（糖尿病、心衰、COPD、肺炎等），及时门诊管理可降低发生。" },
    { term: "EB O/E Ratio", en: "Empirical Bayes shrunk Observed/Expected ratio. Pulls noisy tiny rural counties toward 1.0 while keeping true large outliers sharp.", zh: "经验贝叶斯收缩后的实际/预期比值。把人口极少县的噪声拉回 1.0，保留大县真实异常。" },
    { term: "HRRP / ERR", en: "CMS 30-day readmission penalty program. ERR > 1.0 means more readmissions than expected.", zh: "联邦 30 天再入院削减计划。ERR > 1.0 表示高于全国同条件预期并面临罚款。" },
    { term: "Medi-Cal", en: "California's Medicaid program covering low-income residents and individuals with disabilities.", zh: "加州版 Medicaid 公共医保，覆盖低收入群体与残障人士。" },
    { term: "OSHPD ↔ CCN", en: "Official state-to-federal hospital ID crosswalk linking HCAI financials to CMS quality data (100% HRRP match).", zh: "加州 OSHPD 编号与联邦 CMS CCN 编号官方对照表（HRRP 匹配率 100%）。" },
    { term: "dbt-duckdb", en: "Analytics engineering framework defining staging/mart SQL lineage and automated data tests.", zh: "分析工程框架，管理 SQL 血缘依赖并自动运行数据质量测试。" },
  ];

  const METRIC_CFG = {
    eb_oe_ratio: { label_en: "EB-Shrunk O/E Ratio", label_zh: "EB 收缩 O/E 比值", breaks: [0.85, 0.94, 1.06, 1.15], colors: ["#0E7490", "#6BB0C2", "#DCE4ED", "#E09B5A", "#B83A3A"], fmt: v => v == null ? "Suppressed" : `${v.toFixed(2)}×` },
    pqi_overall_risk_adj_rate: { label_en: "Risk-Adjusted PQI-90 (/100k)", label_zh: "风险调整 PQI-90 (/10万)", breaks: [680, 820, 960, 1120], colors: ["#0E7490", "#6BB0C2", "#DCE4ED", "#E09B5A", "#B83A3A"], fmt: v => v == null ? "Suppressed" : v.toFixed(1) },
    medi_cal_share_pct: { label_en: "Medi-Cal Inpatient Share (%)", label_zh: "Medi-Cal 住院占比 (%)", breaks: [18, 26, 33, 41], colors: ["#E0F2F7", "#8EC5D6", "#458EA8", "#1E5F7E", "#0F2942"], fmt: v => v == null ? "N/A" : `${v.toFixed(1)}%` },
    physician_per_100k: { label_en: "Physicians per 100k", label_zh: "每 10 万人医生数", breaks: [120, 200, 300, 420], colors: ["#B83A3A", "#E09B5A", "#DCE4ED", "#6BB0C2", "#0E7490"], fmt: v => v == null ? "N/A" : v.toFixed(0) },
    uninsured_pct: { label_en: "Uninsured Adults (%)", label_zh: "成人无医保比例 (%)", breaks: [7, 10, 12.5, 15.5], colors: ["#E8F5EC", "#9CC8B0", "#F3D39C", "#D98D49", "#B83A3A"], fmt: v => v == null ? "N/A" : `${v.toFixed(1)}%` },
  };

  const t = k => I18N[LANG][k] || k;
  const fmtNum = (n, d = 0) => n == null ? "—" : Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const fmtMoney = n => n == null ? "—" : "$" + Math.round(n).toLocaleString("en-US");
  const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const colorFor = (val, cfg) => {
    if (val == null) return "#CBD5E1";
    for (let i = 0; i < cfg.breaks.length; i++) if (val < cfg.breaks[i]) return cfg.colors[i];
    return cfg.colors[cfg.colors.length - 1];
  };

  function populateDynamicCopy() {
    const m = DATA.meta;
    const m1 = DATA.models.model1_county_oe;
    const m1b = DATA.models.model1b_longitudinal_did;
    const m2 = DATA.models.model2_hrrp_equity;
    const p24 = DATA.models.model3_ed_and_scenarios.payer_gap_2024;
    const cs = DATA.models.model3_ed_and_scenarios.cost_scenario;
    const s15 = cs.scenarios.find(s => s.reduction_pct === 15);

    document.getElementById("heroLead").textContent = LANG === "zh"
      ? `直接比较原始住院率会误伤低收入与慢病高发社区。本项目用 DuckDB SQL + dbt-duckdb 整合 ${m.total_datasets} 套官方公开数据（${fmtNum(m.total_records)} 行），并打通 2024 年医院财务与 CMS 再入院数据（${m.crosswalk_match_pct.toFixed(0)}% 匹配）。`
      : `Raw hospital rankings often punish safety-net communities. This warehouse combines ${m.total_datasets} official public datasets (${fmtNum(m.total_records)} records) in DuckDB SQL and dbt-duckdb, linking 2024 hospital financials directly to CMS readmissions (${m.crosswalk_match_pct.toFixed(0)}% match).`;

    document.getElementById("metaRecords").textContent = fmtNum(m.total_records);
    document.getElementById("metaCrosswalk").textContent = `${m.crosswalk_match_pct.toFixed(1)}%`;
    document.getElementById("metaQA").textContent = `${m.qa_passed} / ${m.qa_total} PASS`;
    document.getElementById("metaDbt").textContent = `${DATA.dbt_summary.tests_passed} / ${DATA.dbt_summary.tests_total} PASS`;
    const refreshDate = (m.generated_at_utc || "").slice(0, 10) || "—";
    document.getElementById("metaRefresh").textContent = `${refreshDate} (UTC)`;
    const fr = document.getElementById("footerRefresh");
    if (fr) fr.textContent = LANG === "zh"
      ? `数据更新时间：${refreshDate} (UTC) · 每月自动校验刷新`
      : `Data refreshed: ${refreshDate} (UTC) · Monthly quality-gated refresh`;

    document.getElementById("kpiPqi").textContent = fmtNum(m.statewide_pqi90_2024, 1);
    document.getElementById("kpi1Sub").textContent = LANG === "zh"
      ? `${m.pqi_year} 年风险调整 PQI-90 住院率 (/10万成人)`
      : `${m.pqi_year} risk-adjusted PQI-90 per 100k adults`;

    document.getElementById("kpiPenalty").textContent = `${m2.pct_hospitals_any_penalty.toFixed(1)}%`;
    document.getElementById("kpi2Sub").textContent = LANG === "zh"
      ? `FY 2026 ${m2.n_total_hrrp_hospitals_all} 家评估医院中至少 1 项 ERR > 1.0`
      : `≥1 ERR > 1.0 measure across ${m2.n_total_hrrp_hospitals_all} CA hospitals (FY 2026)`;

    document.getElementById("kpiRatio").textContent = `${p24.public_discharge_share_pct.toFixed(0)}% / ${p24.public_revenue_share_pct.toFixed(0)}%`;
    document.getElementById("kpi3Sub").textContent = LANG === "zh"
      ? `${p24.hospital_count} 家可比医院：商保单次净收入是 Medi-Cal 的 ${p24.commercial_to_medi_cal_ratio.toFixed(2)}×`
      : `${p24.hospital_count} hospitals: commercial nets ${p24.commercial_to_medi_cal_ratio.toFixed(2)}× Medi-Cal/disch.`;

    document.getElementById("kpiSavings").textContent = `$${Math.round(s15.savings_medicare_proxy_m)}M`;
    document.getElementById("kpi4Sub").textContent = LANG === "zh"
      ? `压降 ${fmtNum(s15.avoided_admissions)} 次超额住院的 Medicare 参考额`
      : `Illustrative Medicare proxy for ${fmtNum(s15.avoided_admissions)} avoided stays`;

    document.getElementById("spotlightDesc").textContent = LANG === "zh"
      ? `已调整 Medi-Cal 占比、SDOH 复合指数与医生密度（OLS-HC3，n=${m1.n_counties_modeled}，经经验贝叶斯收缩）。点击行可在地图高亮。`
      : `Adjusted for Medi-Cal share, SDOH index & physician density (n=${m1.n_counties_modeled}, EB-shrunk). Click any row to jump on map.`;

    document.getElementById("simDesc").textContent = LANG === "zh"
      ? `基于 2024 年 PQI-90 全州中位数（${cs.benchmark_pqi_median_rate}/10万）估算超额可预防住院，并扣除单例门诊干预成本计算净节省。`
      : `Estimates avoided preventable stays above the CA county median (${cs.benchmark_pqi_median_rate}/100k) and subtracts outpatient program costs for net fiscal impact.`;
    document.getElementById("simGrossLbl").textContent = LANG === "zh"
      ? `Medicare 参考支出 (${fmtMoney(cs.unit_cost_medicare_total_pmt)}/次)`
      : `Gross Medicare proxy (${fmtMoney(cs.unit_cost_medicare_total_pmt)}/stay)`;

    document.getElementById("didDesc").textContent = LANG === "zh"
      ? `${m1b.n_county_years} 个县-年观测（${m1b.n_counties} 县）；疫后持续低位，退保期交互项无显著差异。`
      : `${m1b.n_county_years} county-years (${m1b.n_counties} counties); DiD unwinding interaction null (p=${m1b.did_interactions[1].p_value.toFixed(3)}).`;

    document.getElementById("payer24Desc").textContent = LANG === "zh"
      ? `CA HCAI 2024 年 ${p24.hospital_count} 家可比医院（净收入含住院+门诊）。`
      : `CA HCAI 2024 comparable acute hospitals (n=${p24.hospital_count}; combined inpatient + outpatient net rev.).`;

    document.getElementById("hrrpQDesc").textContent = LANG === "zh"
      ? `FY 2026 CMS HRRP（${m2.n_unique_hospitals} 家匹配医院，${fmtNum(m2.n_hospital_condition_rows)} 条指标）。`
      : `FY 2026 CMS HRRP (${m2.n_unique_hospitals} matched hospitals, ${fmtNum(m2.n_hospital_condition_rows)} measures).`;

    document.getElementById("hospExplorerDesc").textContent = LANG === "zh"
      ? `筛选 ${m2.n_total_hrrp_hospitals_all} 家加州医院的 ${fmtNum(DATA.hospitals_hrrp.length)} 条未屏蔽疾病指标。`
      : `Filter ${fmtNum(DATA.hospitals_hrrp.length)} non-suppressed hospital-condition rows across ${m2.n_total_hrrp_hospitals_all} CA hospitals.`;

    document.getElementById("drgTblDesc").textContent = LANG === "zh"
      ? `汇总自 ${m.total_drg_hospitals} 家加州医院、${m.total_drg_count} 类 MS-DRG（总支付额 $${m.total_medicare_drg_payments_b.toFixed(2)}B）。`
      : `Ranked across ${m.total_drg_count} MS-DRGs and ${m.total_drg_hospitals} California hospitals ($${m.total_medicare_drg_payments_b.toFixed(2)}B total payments).`;

    document.getElementById("dbtDesc").textContent = `dbt-core ${DATA.dbt_summary.dbt_version} — 5 models (3 staging views, 2 mart tables).`;
    document.getElementById("dbtBadge").textContent = `${DATA.dbt_summary.tests_passed} / ${DATA.dbt_summary.tests_total} PASS`;
    document.getElementById("dbtCatchNote").innerHTML = `<strong>${LANG === "zh" ? "真实质检拦截案例：" : "Real data-quality catch:"}</strong> ${esc(DATA.dbt_summary.highlight_catch)}`;
    document.getElementById("qaPassBadge").textContent = `${m.qa_passed} / ${m.qa_total} PASS`;
  }

  function applyLang() {
    document.documentElement.lang = LANG === "zh" ? "zh-Hans" : "en";
    document.querySelectorAll("[data-i18n]").forEach(el => {
      const k = el.getAttribute("data-i18n");
      if (I18N[LANG][k]) el.textContent = I18N[LANG][k];
    });
    document.querySelectorAll(".lang-toggle button").forEach(btn => btn.classList.toggle("active", btn.dataset.lang === LANG));
    document.getElementById("glossaryGrid").innerHTML = GLOSSARY.map(g =>
      `<div class="glossary-item"><strong>${esc(g.term)}</strong>${esc(LANG === "zh" ? g.zh : g.en)}</div>`
    ).join("");
    if (!DATA) return;

    populateDynamicCopy();
    renderStoryPreset(ACTIVE_STORY);
    renderJumpOptions();
    renderMapLegend();
    updateCountyDetail(SELECTED_COUNTY);
    renderOverviewTables();
    populateSimScopes();
    updateSimulator();
    renderModel1Table();
    renderModel2Table();
    populateHospitalFilters();
    renderHospitalsTable();
    renderDrgTable();
    renderSqlPlayground();
    renderDbtAndQaTables();
    document.getElementById("hospPrev").textContent = t("prev");
    document.getElementById("hospNext").textContent = t("next");
    document.getElementById("hospSearch").placeholder = t("search_ph");
  }

  function renderStoryPreset(key) {
    ACTIVE_STORY = key;
    document.querySelectorAll("[data-story]").forEach(b => b.classList.toggle("active", b.dataset.story === key));
    const el = document.getElementById("storyContainer");
    const sp = DATA.story_presets;

    if (key === "butte_vs_sb") {
      const b = sp.butte_vs_sb.find(x => x.county_name === "Butte");
      const s = sp.butte_vs_sb.find(x => x.county_name === "San Bernardino");
      el.innerHTML = `<div class="story-grid">
        <div class="story-card"><h4>Butte County (${LANG === "zh" ? "老龄化县，原始率偏高" : "Older pop., looks worse raw"})</h4>
          <div class="story-kv"><span>${LANG === "zh" ? "原始住院率" : "Raw PQI-90"}</span><strong>${b.pqi_overall_obs_rate.toFixed(1)}</strong></div>
          <div class="story-kv"><span>${LANG === "zh" ? "年龄性别调整后" : "Age/Sex Adjusted"}</span><strong>${b.pqi_overall_risk_adj_rate.toFixed(1)} ↓</strong></div>
          <div class="story-kv"><span>EB O/E / Medi-Cal %</span><strong>${b.eb_oe_ratio.toFixed(2)}× / ${b.medi_cal_share_pct.toFixed(1)}%</strong></div>
        </div>
        <div class="story-card alt"><h4>San Bernardino (${LANG === "zh" ? "年轻安全网县，调整后升" : "Younger pop., hidden severity"})</h4>
          <div class="story-kv"><span>${LANG === "zh" ? "原始住院率" : "Raw PQI-90"}</span><strong>${s.pqi_overall_obs_rate.toFixed(1)}</strong></div>
          <div class="story-kv"><span>${LANG === "zh" ? "年龄性别调整后" : "Age/Sex Adjusted"}</span><strong>${s.pqi_overall_risk_adj_rate.toFixed(1)} ↑</strong></div>
          <div class="story-kv"><span>EB O/E / Medi-Cal %</span><strong>${s.eb_oe_ratio.toFixed(2)}× / ${s.medi_cal_share_pct.toFixed(1)}%</strong></div>
        </div></div>`;
    } else if (key === "sf_hospitals") {
      const u = sp.sf_hospitals.find(x => x.ccn === "050454");
      const z = sp.sf_hospitals.find(x => x.ccn === "050228");
      el.innerHTML = `<div class="story-grid">
        <div class="story-card"><h4>UCSF Medical Center (${u.ownership_group}, ${u.star_rating}★)</h4>
          <div class="story-kv"><span>2024 Medi-Cal %</span><strong>${u.medi_cal_share_2024.toFixed(1)}%</strong></div>
          <div class="story-kv"><span>${LANG === "zh" ? "2024 运营利润率" : "2024 Op. Margin"}</span><strong>+${u.op_margin_2024.toFixed(1)}% (+$${u.net_ops_m.toFixed(1)}M)</strong></div>
          <div class="story-kv"><span>HRRP ERR / ${t("status_pen")}</span><strong>${u.avg_hrrp_err.toFixed(3)} (${u.penalized_measures}/${u.evaluated_measures})</strong></div>
        </div>
        <div class="story-card alt"><h4>Zuckerberg SF General (${z.ownership_group}, ${z.star_rating}★)</h4>
          <div class="story-kv"><span>2024 Medi-Cal %</span><strong>${z.medi_cal_share_2024.toFixed(1)}%</strong></div>
          <div class="story-kv"><span>${LANG === "zh" ? "2024 运营利润率" : "2024 Op. Margin"}</span><strong>${z.op_margin_2024.toFixed(1)}% (-$${Math.abs(z.net_ops_m).toFixed(1)}M)</strong></div>
          <div class="story-kv"><span>HRRP ERR / ${t("status_pen")}</span><strong>${z.avg_hrrp_err.toFixed(3)} (${z.penalized_measures}/${z.evaluated_measures})</strong></div>
        </div></div>`;
    } else {
      const bay = sp.bay_vs_valley.find(x => x.ca_region === "Bay Area");
      const val = sp.bay_vs_valley.find(x => x.ca_region === "Central Valley");
      el.innerHTML = `<div class="story-grid">
        <div class="story-card"><h4>Bay Area (${bay.counties} ${LANG === "zh" ? "县" : "counties"})</h4>
          <div class="story-kv"><span>${LANG === "zh" ? "平均 PQI-90" : "Avg PQI-90"}</span><strong>${bay.avg_pqi90.toFixed(1)}</strong></div>
          <div class="story-kv"><span>${LANG === "zh" ? "平均 Medi-Cal %" : "Avg Medi-Cal %"}</span><strong>${bay.avg_medi_cal_pct.toFixed(1)}%</strong></div>
          <div class="story-kv"><span>${t("th_phys")} / ${LANG === "zh" ? "糖尿病" : "Diabetes"}</span><strong>${bay.avg_phys_100k.toFixed(0)} / ${bay.avg_diabetes_pct.toFixed(1)}%</strong></div>
        </div>
        <div class="story-card alt"><h4>Central Valley (${val.counties} ${LANG === "zh" ? "县" : "counties"})</h4>
          <div class="story-kv"><span>${LANG === "zh" ? "平均 PQI-90" : "Avg PQI-90"}</span><strong>${val.avg_pqi90.toFixed(1)}</strong></div>
          <div class="story-kv"><span>${LANG === "zh" ? "平均 Medi-Cal %" : "Avg Medi-Cal %"}</span><strong>${val.avg_medi_cal_pct.toFixed(1)}%</strong></div>
          <div class="story-kv"><span>${t("th_phys")} / ${LANG === "zh" ? "糖尿病" : "Diabetes"}</span><strong>${val.avg_phys_100k.toFixed(0)} / ${val.avg_diabetes_pct.toFixed(1)}%</strong></div>
        </div></div>`;
    }
  }

  function renderJumpOptions() {
    const sel = document.getElementById("countyJumpSelect");
    const prev = sel.value || SELECTED_COUNTY;
    sel.innerHTML = `<option value="">${esc(t("jump_ph"))}</option>` + DATA.counties.map(c => `<option value="${esc(c.county_name)}">${esc(c.county_name)}</option>`).join("");
    sel.value = prev;
    document.querySelectorAll(".quick-chip").forEach(b => b.classList.toggle("active", b.dataset.jump === SELECTED_COUNTY));
  }

  // ---- SVG Map ----
  function buildMapPaths() {
    const svg = document.getElementById("caMapSvg");
    const tip = document.getElementById("mapTooltip");
    const countyMap = new Map(DATA.counties.map(c => [c.county_name, c]));
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    const cosLat = Math.cos(37.2 * Math.PI / 180);
    const walk = (coords, fn) => typeof coords[0] === "number" ? fn(coords[0], coords[1]) : coords.forEach(c => walk(c, fn));
    GEO.features.forEach(f => walk(f.geometry.coordinates, (lon, lat) => {
      const x = lon * cosLat, y = -lat;
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }));
    const W = 600, H = 680, pad = 16;
    const scale = Math.min((W - 2 * pad) / (maxX - minX), (H - 2 * pad) / (maxY - minY));
    const ox = (W - (maxX - minX) * scale) / 2, oy = (H - (maxY - minY) * scale) / 2;
    const proj = (lon, lat) => [((lon * cosLat - minX) * scale + ox).toFixed(1), ((-lat - minY) * scale + oy).toFixed(1)];
    const ringD = ring => ring.map((pt, i) => `${i ? "L" : "M"}${proj(pt[0], pt[1]).join(",")}`).join("") + "Z";

    svg.innerHTML = "";
    GEO.features.forEach(feat => {
      const cname = feat.properties.name;
      const d = feat.geometry.type === "Polygon" ? feat.geometry.coordinates.map(ringD).join("") : feat.geometry.coordinates.map(p => p.map(ringD).join("")).join("");
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", d);
      path.setAttribute("class", "county-path");
      path.setAttribute("data-county", cname);
      path.setAttribute("tabindex", "0");
      path.setAttribute("role", "button");
      path.setAttribute("aria-label", `${cname} County`);
      path.addEventListener("mouseenter", () => {
        const rec = countyMap.get(cname);
        const cfg = METRIC_CFG[MAP_METRIC];
        tip.innerHTML = `<strong>${esc(cname)} County</strong><br/>${esc(LANG === "zh" ? cfg.label_zh : cfg.label_en)}: <b>${cfg.fmt(rec ? rec[MAP_METRIC] : null)}</b><br/>Medi-Cal: ${rec?.medi_cal_share_pct != null ? rec.medi_cal_share_pct.toFixed(1) + "%" : "N/A"}`;
        tip.style.opacity = "1";
      });
      path.addEventListener("mousemove", e => {
        tip.style.left = Math.min(window.innerWidth - 240, e.clientX + 14) + "px";
        tip.style.top = (e.clientY - 12) + "px";
      });
      path.addEventListener("mouseleave", () => { tip.style.opacity = "0"; });
      path.addEventListener("click", () => selectCounty(cname));
      svg.appendChild(path);
    });
    paintMap();
  }

  function paintMap() {
    const cfg = METRIC_CFG[MAP_METRIC];
    const countyMap = new Map(DATA.counties.map(c => [c.county_name, c]));
    document.querySelectorAll("#caMapSvg .county-path").forEach(path => {
      const cn = path.getAttribute("data-county");
      path.setAttribute("fill", colorFor(countyMap.get(cn)?.[MAP_METRIC], cfg));
      path.classList.toggle("selected", cn === SELECTED_COUNTY);
    });
    document.querySelectorAll(".quick-chip").forEach(b => b.classList.toggle("active", b.dataset.jump === SELECTED_COUNTY));
    const sel = document.getElementById("countyJumpSelect");
    if (sel) sel.value = SELECTED_COUNTY;
  }

  function renderMapLegend() {
    const cfg = METRIC_CFG[MAP_METRIC];
    const b = cfg.breaks;
    const labels = [`< ${b[0]}`, `${b[0]}–${b[1]}`, `${b[1]}–${b[2]}`, `${b[2]}–${b[3]}`, `≥ ${b[3]}`];
    document.getElementById("mapLegend").innerHTML =
      `<span style="font-weight:600; color:var(--navy);">${esc(LANG === "zh" ? cfg.label_zh : cfg.label_en)}:</span>` +
      labels.map((l, i) => `<span class="legend-swatch"><i style="background:${cfg.colors[i]};"></i>${l}</span>`).join("") +
      `<span class="legend-swatch"><i style="background:#CBD5E1;"></i>${t("status_supp")}</span>`;
  }

  function selectCounty(cname) {
    SELECTED_COUNTY = cname;
    paintMap();
    updateCountyDetail(cname);
  }

  function updateCountyDetail(cname) {
    const c = DATA.counties.find(x => x.county_name === cname);
    if (!c) return;
    document.getElementById("detName").textContent = `${c.county_name} County`;
    document.getElementById("detRegion").textContent = `${c.ca_region} · Pop. ${fmtNum(c.total_population)}`;
    const badge = document.getElementById("detBadge");
    badge.className = "badge";
    if (c.oe_status === "Elevated Above Expected") { badge.classList.add("badge-crimson"); badge.textContent = t("status_above"); }
    else if (c.oe_status === "Outperforming Expectations") { badge.classList.add("badge-teal"); badge.textContent = t("status_out"); }
    else if (c.oe_status === "In Line with Peers") { badge.classList.add("badge-gray"); badge.textContent = t("status_peer"); }
    else { badge.classList.add("badge-gray"); badge.textContent = t("status_supp"); }

    document.getElementById("detPqi").textContent = c.pqi_overall_risk_adj_rate != null ? fmtNum(c.pqi_overall_risk_adj_rate, 1) : t("status_supp");
    document.getElementById("detOE").textContent = c.eb_oe_ratio != null ? `${c.eb_oe_ratio.toFixed(2)}× (${c.pqi_oe_ratio.toFixed(2)}×)` : "—";
    document.getElementById("detMediCal").textContent = c.medi_cal_share_pct != null ? `${c.medi_cal_share_pct.toFixed(1)}%` : "—";
    document.getElementById("detPhys").textContent = c.physician_per_100k != null ? `${c.physician_per_100k.toFixed(0)} (${c.phys_retiring_5yr_pct != null ? c.phys_retiring_5yr_pct.toFixed(0) + "% ret." : "—"})` : "—";
    document.getElementById("detPenalty").textContent = c.hrrp_penalized_pct != null ? `${c.hrrp_penalized_pct.toFixed(0)}% (${c.hrrp_penalized_count}/${c.hrrp_measure_count})` : "No HRRP";
    document.getElementById("detMargin").textContent = c.avg_hosp_operating_margin_pct_2024 != null ? `${c.avg_hosp_operating_margin_pct_2024 >= 0 ? "+" : ""}${c.avg_hosp_operating_margin_pct_2024.toFixed(1)}%` : "—";

    document.getElementById("detSummaryLine").innerHTML = c.expected_pqi_rate != null
      ? (LANG === "zh"
          ? `原始 <b>${c.pqi_overall_obs_rate.toFixed(1)}</b> · 预期 <b>${c.expected_pqi_rate.toFixed(1)}</b> · EB 收缩权重 <b>${c.eb_shrinkage_pct.toFixed(0)}%</b>`
          : `Raw <b>${c.pqi_overall_obs_rate.toFixed(1)}</b> · Expected <b>${c.expected_pqi_rate.toFixed(1)}</b> · EB shrinkage <b>${c.eb_shrinkage_pct.toFixed(0)}%</b>`)
      : (LANG === "zh" ? "人口极小，依据加州隐私规定屏蔽。" : "Small-cell privacy suppression preserved as NULL.");

    const swSeries = DATA.pqi_statewide_trends.filter(x => x.pqi_code === 90);
    const years = swSeries.map(x => x.year);
    const cmap = new Map(DATA.pqi_county_series[cname] || []);
    if (charts.spark) charts.spark.destroy();
    charts.spark = new Chart(document.getElementById("countySparkChart"), {
      type: "line",
      data: {
        labels: years,
        datasets: [
          { label: cname, data: years.map(y => cmap.get(y) ?? null), borderColor: "#0F2942", borderWidth: 2.2, pointRadius: 2.4, tension: 0.25 },
          { label: "CA Statewide", data: swSeries.map(x => x.risk_adj_rate_per_100k), borderColor: "#94A3B8", borderDash: [4, 4], borderWidth: 1.5, pointRadius: 0, tension: 0.25 },
        ]
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { boxWidth: 11, font: { size: 10.5 } } } }, scales: { x: { grid: { display: false } }, y: { grid: { color: "#E8EEF4" } } } }
    });
  }

  function renderOverviewTables() {
    const m1 = DATA.models.model1_county_oe;
    const mk = rows => `<thead><tr><th>${t("th_county")}</th><th class="num">${t("th_obs")}</th><th class="num">${t("th_eb")}</th><th class="num">${t("th_phys")}</th></tr></thead><tbody>` +
      rows.map(r => `<tr style="cursor:pointer;" data-pick="${esc(r.county_name)}"><td><strong>${esc(r.county_name)}</strong></td><td class="num">${r.pqi_overall_risk_adj_rate.toFixed(1)}</td><td class="num"><strong>${r.eb_oe_ratio.toFixed(2)}×</strong></td><td class="num">${r.physician_per_100k.toFixed(0)}</td></tr>`).join("") + `</tbody>`;
    const e1 = document.getElementById("tblElevated");
    const e2 = document.getElementById("tblOutperform");
    e1.innerHTML = mk(m1.biggest_elevated_oe);
    e2.innerHTML = mk(m1.top_outperformers_oe);
    [e1, e2].forEach(tbl => tbl.querySelectorAll("tr[data-pick]").forEach(tr => tr.addEventListener("click", () => {
      selectCounty(tr.getAttribute("data-pick"));
      document.getElementById("caMapSvg").scrollIntoView({ behavior: "smooth", block: "center" });
    })));
  }

  // ---- TAB 2 ----
  function initPreventableTab() {
    renderFunnelChart();
    const sel = document.getElementById("pqiConditionSelect");
    const seen = new Set();
    const opts = [];
    DATA.pqi_statewide_trends.forEach(r => { if (!seen.has(r.pqi_code)) { seen.add(r.pqi_code); opts.push(`<option value="${r.pqi_code}">PQI-${r.pqi_code}: ${esc(r.pqi_description)}</option>`); } });
    sel.innerHTML = opts.join("");
    sel.addEventListener("change", renderPqiTrendChart);
    renderPqiTrendChart();

    populateSimScopes();
    ["simScopeSelect", "simSlider", "simCostSlider"].forEach(id => {
      document.getElementById(id).addEventListener("input", updateSimulator);
      document.getElementById(id).addEventListener("change", updateSimulator);
    });
    updateSimulator();
    renderLongitudinalChart();
    renderModel1Table();
  }

  function renderFunnelChart() {
    const valid = DATA.counties.filter(c => c.eb_oe_ratio != null && c.adult_population_18plus > 0);
    const pts = valid.map(c => ({ x: c.adult_population_18plus, y: c.eb_oe_ratio, name: c.county_name, raw: c.pqi_oe_ratio, st: c.oe_status }));
    const sorted = [...valid].sort((a, b) => a.adult_population_18plus - b.adult_population_18plus);
    if (charts.funnel) charts.funnel.destroy();
    charts.funnel = new Chart(document.getElementById("funnelChart"), {
      type: "scatter",
      data: {
        datasets: [
          { label: "Elevated (≥1.15)", data: pts.filter(p => p.st === "Elevated Above Expected"), backgroundColor: "rgba(184,58,58,0.85)", pointRadius: 5.5 },
          { label: "In Line", data: pts.filter(p => p.st === "In Line with Peers"), backgroundColor: "rgba(100,116,139,0.65)", pointRadius: 4.8 },
          { label: "Outperforming (≤0.85)", data: pts.filter(p => p.st === "Outperforming Expectations"), backgroundColor: "rgba(14,116,144,0.85)", pointRadius: 5.5 },
          { label: "95% Upper", type: "line", data: sorted.map(c => ({ x: c.adult_population_18plus, y: c.funnel_95_high })), borderColor: "#94A3B8", borderDash: [4, 4], borderWidth: 1.2, pointRadius: 0 },
          { label: "95% Lower", type: "line", data: sorted.map(c => ({ x: c.adult_population_18plus, y: c.funnel_95_low })), borderColor: "#94A3B8", borderDash: [4, 4], borderWidth: 1.2, pointRadius: 0 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { boxWidth: 10, font: { size: 10.5 } } },
          tooltip: { callbacks: { label: ctx => ctx.raw.name ? `${ctx.raw.name}: EB O/E ${ctx.raw.y.toFixed(2)}× (Raw ${ctx.raw.raw.toFixed(2)}×)` : ctx.dataset.label } }
        },
        scales: {
          x: { type: "logarithmic", title: { display: true, text: "Adult Population 18+ (log scale)" }, grid: { color: "#E8EEF4" } },
          y: { min: 0.25, max: 1.75, title: { display: true, text: "EB-Shrunk O/E Ratio" }, grid: { color: "#E8EEF4" } }
        }
      }
    });
  }

  function renderPqiTrendChart() {
    const code = Number(document.getElementById("pqiConditionSelect").value || 90);
    const rows = DATA.pqi_statewide_trends.filter(r => r.pqi_code === code);
    if (charts.pqiTrend) charts.pqiTrend.destroy();
    charts.pqiTrend = new Chart(document.getElementById("pqiTrendChart"), {
      type: "line",
      data: {
        labels: rows.map(r => r.year),
        datasets: [
          { label: "Risk-Adjusted Rate (/100k)", data: rows.map(r => r.risk_adj_rate_per_100k), borderColor: "#0F2942", backgroundColor: "rgba(14,116,144,0.09)", fill: true, borderWidth: 2.2, tension: 0.25 },
          { label: "3-Yr Rolling Avg", data: rows.map(r => r.rolling_3yr_risk_adj_rate), borderColor: "#0E7490", borderDash: [5, 4], borderWidth: 1.7, pointRadius: 0, tension: 0.25 },
        ]
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { boxWidth: 11 } } }, scales: { x: { grid: { display: false } }, y: { grid: { color: "#E8EEF4" } } } }
    });
  }

  function populateSimScopes() {
    const sel = document.getElementById("simScopeSelect");
    const prev = sel.value || "all_above_median";
    const scopes = DATA.models.model3_ed_and_scenarios.cost_scenario.scopes;
    sel.innerHTML = scopes.map(s => `<option value="${esc(s.key)}">${esc(LANG === "zh" ? s.label_zh : s.label_en)} (${fmtNum(s.excess_admissions)})</option>`).join("");
    sel.value = prev;
  }

  function updateSimulator() {
    const cs = DATA.models.model3_ed_and_scenarios.cost_scenario;
    const scopeKey = document.getElementById("simScopeSelect").value || "all_above_median";
    const scope = cs.scopes.find(s => s.key === scopeKey) || cs.scopes[0];
    const pct = Number(document.getElementById("simSlider").value);
    const progPerCase = Number(document.getElementById("simCostSlider").value);

    const avoided = scope.excess_admissions * (pct / 100);
    const grossM = avoided * cs.unit_cost_medicare_total_pmt / 1e6;
    const costM = avoided * progPerCase / 1e6;
    const netM = grossM - costM;
    const roi = costM > 0 ? grossM / costM : null;

    document.getElementById("simPctLabel").textContent = `${pct}%`;
    document.getElementById("simCostLabel").textContent = fmtMoney(progPerCase);
    document.getElementById("simAvoided").textContent = fmtNum(Math.round(avoided));
    document.getElementById("simGross").textContent = `$${grossM.toFixed(1)}M`;
    document.getElementById("simProgCost").textContent = `$${costM.toFixed(1)}M`;
    const netEl = document.getElementById("simNet");
    netEl.textContent = `${netM >= 0 ? "$" : "-$"}${Math.abs(netM).toFixed(1)}M`;
    netEl.style.color = netM >= 0 ? "#166534" : "#B83A3A";
    document.getElementById("simRoi").textContent = roi != null ? `${roi.toFixed(1)}×` : "∞";
  }

  function renderLongitudinalChart() {
    const rows = DATA.models.model1b_longitudinal_did.yearly_group_means;
    if (charts.longChart) charts.longChart.destroy();
    charts.longChart = new Chart(document.getElementById("longitudinalChart"), {
      type: "line",
      data: {
        labels: rows.map(r => r.year),
        datasets: [
          { label: "High Medi-Cal Counties (Pre-2020 Top Half)", data: rows.map(r => r.high_mc_avg), borderColor: "#B83A3A", borderWidth: 2.3, tension: 0.2 },
          { label: "Low Medi-Cal Counties (Bottom Half)", data: rows.map(r => r.low_mc_avg), borderColor: "#0E7490", borderWidth: 2.3, tension: 0.2 },
        ]
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { boxWidth: 11 } } }, scales: { x: { grid: { display: false } }, y: { title: { display: true, text: "Mean Risk-Adj. PQI-90 (/100k)" }, grid: { color: "#E8EEF4" } } } }
    });
  }

  function renderModel1Table() {
    const m1 = DATA.models.model1_county_oe;
    const m1b = DATA.models.model1b_longitudinal_did;
    document.getElementById("m1SubText").textContent = `1A: n=${m1.n_counties_modeled}, R²=${m1.r_squared}, max VIF=${m1.sensitivity.max_vif_collapsed_model} · 1B: n=${m1b.n_county_years} county-years.`;
    const rows = [
      ...m1.coefficients.slice(1).map(c => ({ lbl: `[1A] ${c.label}`, val: `${c.coef >= 0 ? "+" : ""}${c.coef.toFixed(1)}`, ci: `[${c.ci_low.toFixed(1)}, ${c.ci_high.toFixed(1)}]`, p: c.p_value.toFixed(4) })),
      ...m1b.mixedlm_estimates.slice(1).map(c => ({ lbl: `[1B-MLM] ${c.label}`, val: `${c.coef >= 0 ? "+" : ""}${c.coef.toFixed(1)}`, ci: `[${c.ci_low.toFixed(1)}, ${c.ci_high.toFixed(1)}]`, p: c.p_value < 0.0001 ? "<0.0001" : c.p_value.toFixed(4) })),
      ...m1b.did_interactions.map(c => ({ lbl: `[1B-DiD] ${c.label}`, val: `${c.coef >= 0 ? "+" : ""}${c.coef.toFixed(1)}`, ci: `[${c.ci_low.toFixed(1)}, ${c.ci_high.toFixed(1)}]`, p: c.p_value.toFixed(4) })),
    ];
    document.getElementById("tblModel1").innerHTML =
      `<thead><tr><th>${t("th_predictor")}</th><th class="num">${t("th_coef")}</th><th class="num">${t("th_ci")}</th><th class="num">${t("th_p")}</th></tr></thead><tbody>` +
      rows.map(r => `<tr><td>${esc(r.lbl)}</td><td class="num">${esc(r.val)}</td><td class="num">${esc(r.ci)}</td><td class="num">${esc(r.p)}</td></tr>`).join("") + `</tbody>`;
  }

  // ---- TAB 3 ----
  function initHospitalsTab() {
    renderPayerGapChart();
    renderTab3RightChart();
    renderHrrpQuartileChart();
    renderModel2Table();
    populateHospitalFilters();
    renderHospitalsTable();

    document.querySelectorAll("#tab3RightPills button").forEach(btn => btn.addEventListener("click", () => {
      TAB3_RIGHT_MODE = btn.dataset.t3;
      document.querySelectorAll("#tab3RightPills button").forEach(b => b.classList.toggle("active", b.dataset.t3 === TAB3_RIGHT_MODE));
      renderTab3RightChart();
    }));
    ["hospSearch", "hospConditionFilter", "hospOwnerFilter", "hospPenaltyFilter"].forEach(id => {
      document.getElementById(id).addEventListener("input", () => { HOSP_PAGE = 1; renderHospitalsTable(); });
      document.getElementById(id).addEventListener("change", () => { HOSP_PAGE = 1; renderHospitalsTable(); });
    });
    document.getElementById("hospPrev").addEventListener("click", () => { if (HOSP_PAGE > 1) { HOSP_PAGE--; renderHospitalsTable(); } });
    document.getElementById("hospNext").addEventListener("click", () => { HOSP_PAGE++; renderHospitalsTable(); });
  }

  function renderPayerGapChart() {
    const order = ["Commercial / Private", "Medi-Cal", "Medicare"];
    const ordered = order.map(k => DATA.payer_financial_gap_2024.find(r => r.payer_group === k)).filter(Boolean);
    if (charts.payerGap) charts.payerGap.destroy();
    charts.payerGap = new Chart(document.getElementById("payerGapChart"), {
      type: "bar",
      data: {
        labels: ordered.map(r => r.payer_group),
        datasets: [
          { label: "Discharges Share (%)", data: ordered.map(r => r.discharge_share_pct), backgroundColor: "#94A3B8", borderRadius: 4 },
          { label: "Net Patient Rev. Share (%)", data: ordered.map(r => r.revenue_share_pct), backgroundColor: "#0F2942", borderRadius: 4 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: "bottom" }, tooltip: { callbacks: { afterBody: items => `Combined rev./disch.: ${fmtMoney(ordered[items[0].dataIndex].net_rev_per_discharge_all_care)}` } } },
        scales: { y: { max: 50, grid: { color: "#E8EEF4" } }, x: { grid: { display: false } } }
      }
    });
  }

  function renderTab3RightChart() {
    if (charts.tab3R) charts.tab3R.destroy();
    if (TAB3_RIGHT_MODE === "margin") {
      const mg = DATA.models.model2_hrrp_equity.margin_by_mc_quartile_all_2024;
      charts.tab3R = new Chart(document.getElementById("tab3RightChart"), {
        type: "bar",
        data: {
          labels: mg.map(r => r.quartile),
          datasets: [{ label: "Median 2024 Operating Margin (%)", data: mg.map(r => r.median_margin_pct), backgroundColor: ["#0E7490", "#C26D1F", "#C26D1F", "#B83A3A"], borderRadius: 5 }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { display: false }, tooltip: { callbacks: { afterLabel: ctx => `${mg[ctx.dataIndex].pct_negative_margin}% operating at a loss (n=${mg[ctx.dataIndex].hospitals})` } } },
          scales: { y: { title: { display: true, text: "Median Margin (%)" }, grid: { color: "#E8EEF4" } }, x: { grid: { display: false } } }
        }
      });
    } else {
      const tr = DATA.county_medi_cal_trend;
      charts.tab3R = new Chart(document.getElementById("tab3RightChart"), {
        type: "line",
        data: {
          labels: tr.map(r => r.year),
          datasets: [
            { label: "Medi-Cal (%)", data: tr.map(r => r.statewide_mc_pct), borderColor: "#C26D1F", borderWidth: 2.3, tension: 0.2 },
            { label: "Medicare (%)", data: tr.map(r => r.statewide_mcar_pct), borderColor: "#0F2942", borderWidth: 2.0, tension: 0.2 },
            { label: "Commercial (%)", data: tr.map(r => r.statewide_com_pct), borderColor: "#0E7490", borderWidth: 2.0, tension: 0.2 },
          ]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { boxWidth: 11 } } }, scales: { x: { grid: { display: false } }, y: { title: { display: true, text: "Share of CA Discharges (%)" }, grid: { color: "#E8EEF4" } } } }
      });
    }
  }

  function renderHrrpQuartileChart() {
    const qs = DATA.models.model2_hrrp_equity.by_medi_cal_quartile;
    if (charts.hrrpQ) charts.hrrpQ.destroy();
    charts.hrrpQ = new Chart(document.getElementById("hrrpQuartileChart"), {
      type: "bar",
      data: {
        labels: qs.map(q => `${q.quartile.split(" ")[0]} (${q.mc_range})`),
        datasets: [{ label: "Measures Penalized (%)", data: qs.map(q => q.pct_measures_penalized), backgroundColor: ["#64748B", "#0E7490", "#C26D1F", "#B83A3A"], borderRadius: 5 }]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { callbacks: { afterLabel: ctx => `Mean ERR: ${qs[ctx.dataIndex].mean_err.toFixed(3)}` } } },
        scales: { y: { max: 85, title: { display: true, text: "Penalized (%)" }, grid: { color: "#E8EEF4" } }, x: { grid: { display: false } } }
      }
    });
  }

  function renderModel2Table() {
    const m2 = DATA.models.model2_hrrp_equity;
    document.getElementById("tblModel2").innerHTML =
      `<thead><tr><th>${t("th_predictor")}</th><th class="num">${t("th_or")}</th><th class="num">${t("th_ci")}</th><th class="num">${t("th_p")}</th></tr></thead><tbody>` +
      m2.logit_odds_ratios.map(lr => `<tr><td><strong>${esc(lr.label)}</strong></td><td class="num"><strong>${lr.odds_ratio.toFixed(2)}×</strong></td><td class="num">[${lr.ci_low.toFixed(2)}, ${lr.ci_high.toFixed(2)}]</td><td class="num">${lr.p_value.toFixed(4)}</td></tr>`).join("") + `</tbody>`;
  }

  function populateHospitalFilters() {
    const condSel = document.getElementById("hospConditionFilter");
    const ownSel = document.getElementById("hospOwnerFilter");
    const penSel = document.getElementById("hospPenaltyFilter");
    const cVal = condSel.value, oVal = ownSel.value, pVal = penSel.value;
    condSel.innerHTML = `<option value="">${esc(t("all_cond"))}</option>` + [...new Set(DATA.hospitals_hrrp.map(h => h.condition_label))].sort().map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
    ownSel.innerHTML = `<option value="">${esc(t("all_own"))}</option>` + [...new Set(DATA.hospitals_hrrp.map(h => h.ownership_group))].sort().map(o => `<option value="${esc(o)}">${esc(o)}</option>`).join("");
    penSel.innerHTML = `<option value="">${esc(t("all_stat"))}</option><option value="yes">${esc(t("pen_yes"))}</option><option value="no">${esc(t("pen_no"))}</option>`;
    condSel.value = cVal; ownSel.value = oVal; penSel.value = pVal;
  }

  function renderHospitalsTable() {
    const q = document.getElementById("hospSearch").value.trim().toLowerCase();
    const cond = document.getElementById("hospConditionFilter").value;
    const own = document.getElementById("hospOwnerFilter").value;
    const pen = document.getElementById("hospPenaltyFilter").value;
    const filtered = DATA.hospitals_hrrp.filter(h => {
      if (q && !(h.facility_name.toLowerCase().includes(q) || (h.city || "").toLowerCase().includes(q) || (h.county_name || "").toLowerCase().includes(q))) return false;
      if (cond && h.condition_label !== cond) return false;
      if (own && h.ownership_group !== own) return false;
      if (pen === "yes" && !h.is_penalized_err) return false;
      if (pen === "no" && h.is_penalized_err) return false;
      return true;
    });
    const totalPages = Math.max(1, Math.ceil(filtered.length / HOSP_PAGE_SIZE));
    if (HOSP_PAGE > totalPages) HOSP_PAGE = totalPages;
    const start = (HOSP_PAGE - 1) * HOSP_PAGE_SIZE;
    const pageRows = filtered.slice(start, start + HOSP_PAGE_SIZE);

    document.getElementById("tblHospitals").innerHTML =
      `<thead><tr><th>${t("th_hosp")}</th><th>${t("th_county")}</th><th>${t("th_cond")}</th><th class="num">${t("th_mc24")}</th><th class="num">${t("th_margin")}</th><th class="num">${t("th_err")}</th><th>${t("th_status")}</th></tr></thead><tbody>` +
      (pageRows.length ? pageRows.map(h => `<tr>
        <td><strong>${esc(h.facility_name)}</strong><div style="font-size:11px; color:var(--muted);">${esc(h.ownership_group)} · CCN ${esc(h.ccn)}</div></td>
        <td>${esc(h.county_name || "—")}</td>
        <td>${esc(h.condition_label)}</td>
        <td class="num">${h.hosp_medi_cal_share_2024 != null ? h.hosp_medi_cal_share_2024.toFixed(1) + "%" : "—"}</td>
        <td class="num" style="color:${h.hosp_op_margin_2024 < 0 ? "var(--crimson)" : "var(--ink)"};">${h.hosp_op_margin_2024 != null ? (h.hosp_op_margin_2024 >= 0 ? "+" : "") + h.hosp_op_margin_2024.toFixed(1) + "%" : "—"}</td>
        <td class="num"><strong>${h.excess_readmission_ratio.toFixed(3)}</strong></td>
        <td><span class="badge ${h.is_penalized_err ? "badge-crimson" : "badge-green"}">${h.is_penalized_err ? t("status_pen") : t("status_ok")}</span></td>
      </tr>`).join("") : `<tr><td colspan="7" style="text-align:center; color:var(--muted); padding:18px;">—</td></tr>`) + `</tbody>`;
    document.getElementById("hospPageInfo").textContent = `${filtered.length ? start + 1 : 0}–${Math.min(start + HOSP_PAGE_SIZE, filtered.length)} / ${fmtNum(filtered.length)} (${HOSP_PAGE}/${totalPages})`;
    document.getElementById("hospPrev").disabled = HOSP_PAGE <= 1;
    document.getElementById("hospNext").disabled = HOSP_PAGE >= totalPages;
  }

  // ---- TAB 4 ----
  function initEdTab() {
    const sel = document.getElementById("edRegionSelect");
    const regions = ["STATEWIDE", ...[...new Set(DATA.ed_recovery.map(r => r.ca_region))].filter(r => r !== "STATEWIDE").sort()];
    sel.innerHTML = regions.map(r => `<option value="${esc(r)}">${esc(r === "STATEWIDE" ? "California Statewide" : r)}</option>`).join("");
    sel.addEventListener("change", renderEdChart);
    renderEdChart();
    renderDrgChart();
    renderDrgTable();
  }

  function renderEdChart() {
    const reg = document.getElementById("edRegionSelect").value || "STATEWIDE";
    const rows = DATA.ed_recovery.filter(r => r.ca_region === reg).sort((a, b) => a.year - b.year);
    if (charts.edChart) charts.edChart.destroy();
    charts.edChart = new Chart(document.getElementById("edRecoveryChart"), {
      type: "line",
      data: {
        labels: rows.map(r => r.year),
        datasets: [
          { label: "ED Encounters (M)", data: rows.map(r => +(r.ed_total_encounters / 1e6).toFixed(2)), borderColor: "#0F2942", borderWidth: 2.3, yAxisID: "y", tension: 0.2 },
          { label: "Admit Conversion (%)", data: rows.map(r => r.admit_conversion_pct), borderColor: "#C26D1F", borderDash: [5, 4], borderWidth: 2, yAxisID: "y1", tension: 0.2 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } },
        scales: { x: { grid: { display: false } }, y: { position: "left", grid: { color: "#E8EEF4" } }, y1: { position: "right", grid: { drawOnChartArea: false } } }
      }
    });
  }

  function renderDrgChart() {
    const top8 = DATA.top_drgs.slice(0, 8);
    if (charts.drgChart) charts.drgChart.destroy();
    charts.drgChart = new Chart(document.getElementById("drgBarChart"), {
      type: "bar",
      data: {
        labels: top8.map(d => `DRG ${d.drg_code}: ${d.drg_description.slice(0, 22)}…`),
        datasets: [
          { label: "Avg. Charge ($)", data: top8.map(d => d.wavg_submitted_charge), backgroundColor: "#CBD5E1", borderRadius: 3 },
          { label: "Avg. Medicare Pay ($)", data: top8.map(d => d.wavg_medicare_payment), backgroundColor: "#0E7490", borderRadius: 3 },
        ]
      },
      options: { indexAxis: "y", responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } }, scales: { x: { ticks: { callback: v => "$" + (v / 1e6).toFixed(1) + "M" }, grid: { color: "#E8EEF4" } }, y: { grid: { display: false }, ticks: { font: { size: 11 } } } } }
    });
  }

  function renderDrgTable() {
    document.getElementById("tblDrg").innerHTML =
      `<thead><tr><th>${t("th_rank")}</th><th>${t("th_drg")}</th><th class="num">${t("th_disch")}</th><th class="num">${t("th_spend")}</th><th class="num">${t("th_charge")}</th><th class="num">${t("th_pmt")}</th><th class="num">${t("th_markup")}</th></tr></thead><tbody>` +
      DATA.top_drgs.map(d => `<tr><td>#${d.payment_rank}</td><td><strong>${esc(d.drg_code)}</strong> · ${esc(d.drg_description)}</td><td class="num">${fmtNum(d.total_discharges)}</td><td class="num"><strong>$${(d.total_medicare_payments / 1e6).toFixed(1)}M</strong></td><td class="num">${fmtMoney(d.wavg_submitted_charge)}</td><td class="num">${fmtMoney(d.wavg_medicare_payment)}</td><td class="num">${d.charge_to_medicare_ratio.toFixed(1)}×</td></tr>`).join("") + `</tbody>`;
  }

  // ---- TAB 5 ----
  function renderSqlPlayground() {
    if (!ACTIVE_SQL_ID) ACTIVE_SQL_ID = DATA.sql_playground[0].id;
    const pills = document.getElementById("sqlPlayPills");
    pills.innerHTML = DATA.sql_playground.map(q => `<button class="pill ${q.id === ACTIVE_SQL_ID ? "active" : ""}" type="button" data-q="${esc(q.id)}">${esc(LANG === "zh" ? q.title_zh : q.title_en)}</button>`).join("");
    pills.querySelectorAll("button").forEach(b => b.addEventListener("click", () => { ACTIVE_SQL_ID = b.dataset.q; renderSqlPlayground(); }));
    const cur = DATA.sql_playground.find(q => q.id === ACTIVE_SQL_ID) || DATA.sql_playground[0];
    document.getElementById("sqlPlayNote").textContent = LANG === "zh" ? cur.note_zh : cur.note_en;
    document.getElementById("sqlPlayCode").textContent = cur.sql;
    document.getElementById("tblSqlResult").innerHTML =
      `<thead><tr>${cur.columns.map(c => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>` +
      cur.rows.map(r => `<tr>${cur.columns.map(c => `<td class="tabular">${esc(r[c] ?? "—")}</td>`).join("")}</tr>`).join("") + `</tbody>`;
  }

  function renderDbtAndQaTables() {
    document.getElementById("tblDbt").innerHTML =
      `<thead><tr><th>${t("th_model")}</th><th>${t("th_layer")}</th><th>${t("th_upstream")}</th></tr></thead><tbody>` +
      DATA.dbt_summary.models.map(m => `<tr><td style="font-family:var(--font-mono); font-size:12px;"><strong>${esc(m.name)}</strong></td><td>${esc(m.layer)}</td><td style="font-family:var(--font-mono); font-size:11.5px; color:var(--muted);">${esc(m.upstream)}</td></tr>`).join("") + `</tbody>`;

    document.getElementById("tblQA").innerHTML =
      `<thead><tr><th>${t("th_id")}</th><th>${t("th_cat")}</th><th>${t("th_check")}</th><th>${t("th_obsval")}</th><th>${t("th_expval")}</th><th>${t("th_status")}</th></tr></thead><tbody>` +
      DATA.qa_audit.map(q => `<tr><td style="font-family:var(--font-mono); font-size:11.5px;">${esc(q.check_id)}</td><td>${esc(q.category)}</td><td>${esc(q.check_name)}</td><td class="tabular">${esc(q.observed_value)}</td><td class="tabular" style="color:var(--muted);">${esc(q.expected_value)}</td><td><span class="badge badge-green">${esc(q.status)}</span></td></tr>`).join("") + `</tbody>`;

    document.getElementById("tblWarehouse").innerHTML =
      `<thead><tr><th>${t("th_table")}</th><th>${t("th_layer")}</th><th class="num">${t("th_rows")}</th></tr></thead><tbody>` +
      DATA.warehouse_tables.map(w => `<tr><td style="font-family:var(--font-mono); font-size:11.5px;">${esc(w.table)}</td><td><span class="badge badge-gray">${esc(w.layer)}</span></td><td class="num">${fmtNum(w.rows)}</td></tr>`).join("") + `</tbody>`;
  }

  function wireUI() {
    document.querySelectorAll(".tab-btn").forEach(btn => btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      document.querySelectorAll(".tab-btn").forEach(b => { b.classList.toggle("active", b.dataset.tab === target); b.setAttribute("aria-selected", b.dataset.tab === target ? "true" : "false"); });
      document.querySelectorAll(".tab-panel").forEach(p => p.classList.toggle("active", p.id === `panel-${target}`));
      Object.values(charts).forEach(ch => ch && ch.resize && ch.resize());
    }));
    document.querySelectorAll("#mapMetricPills .pill").forEach(btn => btn.addEventListener("click", () => {
      MAP_METRIC = btn.dataset.metric;
      document.querySelectorAll("#mapMetricPills .pill").forEach(b => b.classList.toggle("active", b.dataset.metric === MAP_METRIC));
      paintMap();
      renderMapLegend();
    }));
    document.querySelectorAll("[data-story]").forEach(btn => btn.addEventListener("click", () => {
      renderStoryPreset(btn.dataset.story);
      if (btn.dataset.story === "butte_vs_sb") selectCounty("San Bernardino");
      else if (btn.dataset.story === "sf_hospitals") selectCounty("San Francisco");
      else if (btn.dataset.story === "bay_vs_valley") selectCounty("Fresno");
    }));
    document.getElementById("countyJumpSelect").addEventListener("change", e => { if (e.target.value) selectCounty(e.target.value); });
    document.querySelectorAll(".quick-chip").forEach(btn => btn.addEventListener("click", () => selectCounty(btn.dataset.jump)));
    document.querySelectorAll(".lang-toggle button").forEach(btn => btn.addEventListener("click", () => { LANG = btn.dataset.lang; applyLang(); }));
    document.getElementById("glossaryToggleBtn").addEventListener("click", () => document.getElementById("glossaryDrawer").classList.toggle("open"));
  }

  async function boot() {
    wireUI();
    const [dRes, gRes] = await Promise.all([fetch("data/dashboard_payload.json"), fetch("data/ca_counties.geojson")]);
    DATA = await dRes.json();
    GEO = await gRes.json();
    buildMapPaths();
    initPreventableTab();
    initHospitalsTab();
    initEdTab();
    applyLang();
  }

  window.addEventListener("DOMContentLoaded", () => {
    boot().catch(err => {
      console.error(err);
      document.querySelector(".container").insertAdjacentHTML("afterbegin", `<div class="callout amber"><strong>Failed to load dashboard payload.</strong> Serve via HTTP rather than opening <code>file://</code> directly.</div>`);
    });
  });
})();
