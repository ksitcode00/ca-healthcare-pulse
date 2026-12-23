(() => {
  "use strict";

  let DATA = null;
  let GEO = null;
  let LANG = "en";
  let MAP_METRIC = "pqi_oe_ratio";
  let SELECTED_COUNTY = "San Bernardino";
  let HOSP_PAGE = 1;
  const HOSP_PAGE_SIZE = 12;

  const charts = {};

  const I18N = {
    en: {
      brand_title: "California Healthcare Pulse",
      brand_sub: "Official HCAI, CMS & CDC Public Data",
      btn_glossary: "Plain-Language Guide",
      btn_pdf: "2-Page Policy Brief (PDF)",
      btn_github: "GitHub & SQL",
      hero_title: "Where should California invest to reduce preventable hospitalizations and readmission penalties?",
      hero_lead: "Raw hospital rankings often punish safety-net communities serving sicker, lower-income residents. This public-data analytics warehouse combines 10 official California and federal datasets in DuckDB SQL to separate community burden from care-delivery gaps.",
      meta_records_lbl: "Official records",
      meta_counties_lbl: "California counties",
      meta_hospitals_lbl: "HRRP hospitals modeled",
      meta_qa_lbl: "Automated SQL QA checks",
      glossary_title: "Plain-Language Metric Guide",
      glossary_desc: "Quick definitions for healthcare and government terms used across this dashboard.",
      kpi1_lbl: "Statewide Preventable Rate (2024)",
      kpi1_sub: "Risk-adjusted PQI-90 hospitalizations per 100k adults",
      kpi2_lbl: "CA Hospitals w/ ≥1 Penalty",
      kpi2_sub: "Excess readmissions above federal peer benchmark (FY 2026)",
      kpi3_lbl: "Commercial vs. Medi-Cal Pay",
      kpi3_sub: "Avg. net revenue per inpatient stay (2015 HCAI benchmark)",
      kpi4_lbl: "15% Reduction Benchmark",
      kpi4_sub: "Illustrative Medicare payment proxy for avoided stays",
      tab_overview: "Overview & California Map",
      tab_preventable: "Preventable Care & Simulator",
      tab_hospitals: "Hospitals & Payer Mix",
      tab_ed: "ED Recovery & Medicare Costs",
      tab_sql: "SQL Warehouse & Data Quality",
      overview_callout: "<strong>Why raw rankings mislead:</strong> A county with older residents (like Butte: <strong>1,580</strong> raw vs. <strong>1,311</strong> age/sex-adjusted) looks far worse before adjustment, while a younger high-Medi-Cal county (like San Bernardino: <strong>1,128</strong> raw vs. <strong>1,230</strong> adjusted) looks deceptively milder. Click any county below to inspect both raw outcomes and peer-adjusted expectations.",
      map_title: "California 58-County Explorer",
      map_desc: "Switch metrics or click a county to compare preventable care, payer mix, and chronic burden.",
      metric_oe: "O/E Ratio",
      metric_pqi: "PQI-90 Rate",
      metric_medical: "Medi-Cal %",
      metric_uninsured: "Uninsured %",
      metric_diabetes: "Diabetes %",
      det_pqi_lbl: "Risk-Adj. PQI-90 (/100k)",
      det_oe_lbl: "Observed / Expected (O/E)",
      det_mc_lbl: "Medi-Cal Discharge Share",
      det_pen_lbl: "HRRP Measures Penalized",
      det_ed_lbl: "ED Visits per 1k Residents",
      det_diab_lbl: "Adult Diabetes / Uninsured",
      det_note: "ICD-10 trend (2016–2024). Small suppressed counties (Alpine, Sierra) are shown in gray and never replaced with zero.",
      spotlight_title: "Counties Far Above vs. Far Below Peer Expectations (2024 PQI-90)",
      spotlight_desc: "Adjusted for Medi-Cal share and SDOH/chronic burden index (OLS-HC3, n=56 unsuppressed counties). Click any row to highlight it on the map.",
      tbl_elevated: "Highest Above Expected (O/E ≥ 1.15)",
      tbl_outperform: "Strongest Outperformers (O/E ≤ 0.85)",
      pqi_trend_title: "Statewide Preventable Hospitalizations (ICD-10)",
      pqi_trend_desc: "Starts in 2016 to avoid the artificial ICD-9 to ICD-10 coding break.",
      oe_scatter_title: "Observed vs. Expected County Rates (2024)",
      oe_scatter_desc: "Counties above the dashed line had more preventable stays than SDOH peers.",
      sim_title: "What-If Policy Savings Simulator",
      sim_desc: "Explore illustrative inpatient stays and spending benchmarks if California reduced excess preventable hospitalizations across the 28 counties above the state median (862.9 / 100k).",
      sim_label: "Target reduction in excess preventable admissions above peer median:",
      sim_avoided_lbl: "Avoided inpatient stays / year",
      sim_medicare_lbl: "Medicare payment proxy ($24,038/stay)",
      sim_hcai_lbl: "HCAI all-payer net rev. benchmark (2015)",
      sim_note: "Note: Illustrative planning benchmarks only — not causal ROI forecasts. Assumes unit cost equals average inpatient payment/revenue; actual savings depend on outpatient program costs.",
      m1_tbl_title: "Model 1 Summary: County Risk-Adjustment Regression (OLS with HC3 SEs)",
      payer_title: "Discharges vs. Net Revenue Share by Payer",
      payer_desc: "Historical CA HCAI comparable hospitals (2010–2015): public payers carry most volume, commercial carries revenue.",
      hrrp_q_title: "Readmission Penalties by County Medi-Cal Share",
      hrrp_q_desc: "FY 2026 CMS HRRP: share of evaluated condition measures exceeding ERR > 1.0.",
      m2_tbl_title: "Model 2 Summary: Safety-Net Equity & Ownership (Hospital-Clustered)",
      m2_tbl_desc: "Excludes CMS Star Rating (circular) and collinear SDOH items (r = 0.92–0.96 with Medi-Cal) to prevent bias.",
      hosp_explorer_title: "California Hospital Readmission Explorer (FY 2026)",
      hosp_explorer_desc: "Filter 1,030 non-suppressed hospital-condition scores across 250 California hospitals.",
      ed_chart_title: "ED Encounters & Admission Conversion (2012–2025)",
      ed_chart_desc: "Visits rebounded past 2019 while inpatient admission share remains elevated.",
      drg_chart_title: "Top California Medicare DRGs: Charges vs. Payments",
      drg_chart_desc: "Billed chargemaster prices are multiple times actual Medicare payments.",
      drg_tbl_title: "Top 15 California Inpatient MS-DRGs by Total Medicare Spend",
      drg_tbl_desc: "Ranked across 410 MS-DRGs and 272 California acute care hospitals ($9.62B total payments).",
      pipe_title: "End-to-End Analytics Warehouse Pipeline",
      pipe_desc: "Deterministic, reproducible workflow built natively on Mac with DuckDB SQL, Python statsmodels, LaTeX, and GitHub Pages.",
      p1_t: "10 Official Sources",
      p1_d: "CA HCAI (PQI, ED, Payer), CMS (HRRP, Hospital Info, MS-DRG), CDC PLACES, GeoJSON. 98,502 records.",
      p2_t: "DuckDB Star Schema",
      p2_d: "County macro, zero-padded CCN keys, ICD-9/10 flag, 5 dimensions, 7 facts, 7 analytics marts.",
      p3_t: "15 SQL QA Checks",
      p3_d: "Uniqueness, 58-county completeness, 98.9% join rates, small-cell privacy suppression preserved.",
      p4_t: "Biostat Modeling",
      p4_d: "HC3 OLS/WLS O/E ratios, VIF checks, hospital-clustered HRRP equity models, cost scenarios.",
      p5_t: "Executive Delivery",
      p5_d: "Bilingual web dashboard, 2-page LaTeX Policy Brief PDF, and 9 Tableau-ready CSV exports.",
      qa_tbl_title: "Automated Data Quality & Privacy Suppression Audit",
      qa_tbl_desc: "Generated directly from sql/04_data_quality_checks.sql inside warehouse/ca_healthcare.duckdb.",
      sql_viewer_title: "Inspect Warehouse SQL",
      sql_viewer_desc: "Real production SQL snippets from the repository.",
      wh_tbl_title: "Star-Schema Table Inventory",
      wh_tbl_desc: "Row counts across dimensions, facts, marts, and audit tables.",
      footer_by: "Built by Ka Wai Sit, M.S. Biostatistics",
      footer_portfolio: "Analytics Portfolio",
      footer_note: "Public, de-identified data only (CA HCAI, CMS, CDC PLACES). Observational associations are not causal effects.",
    },
    zh: {
      brand_title: "加州医疗利用率、质量与公平性分析平台",
      brand_sub: "官方 HCAI、CMS 与 CDC 公开数据",
      btn_glossary: "术语通俗指南",
      btn_pdf: "2页政策简报 (PDF)",
      btn_github: "GitHub 与 SQL",
      hero_title: "加州应把资源投向哪里，才能有效减少可预防住院与再入院罚款？",
      hero_lead: "直接比较医院原始指标往往误伤服务低收入与高慢病群体的安全网医院。本项目用 DuckDB SQL 整合 10 套加州与联邦官方公开数据，通过风险调整模型把“社区负担”与“医疗服务差距”清晰分开。",
      meta_records_lbl: "官方数据总行数",
      meta_counties_lbl: "覆盖加州县数",
      meta_hospitals_lbl: "HRRP 评估医院数",
      meta_qa_lbl: "自动 SQL 质检项",
      glossary_title: "核心指标通俗指南",
      glossary_desc: "帮助非医疗背景的招聘经理与政策读者在 10 秒内看懂关键术语。",
      kpi1_lbl: "加州可预防住院率 (2024)",
      kpi1_sub: "风险调整后每 10 万成年人 PQI-90 住院次数",
      kpi2_lbl: "存在 ≥1 项罚款的加州医院",
      kpi2_sub: "30天再入院率超过联邦基准 (FY 2026 HRRP)",
      kpi3_lbl: "商保 vs. Medi-Cal 单次收入比",
      kpi3_sub: "平均每次住院净收入对比 (2015 HCAI 基准)",
      kpi4_lbl: "15% 压降情景测算",
      kpi4_sub: "可避免超额住院的 Medicare 支付参考额",
      tab_overview: "总览与加州地图",
      tab_preventable: "可预防住院与模拟器",
      tab_hospitals: "医院罚款与付费结构",
      tab_ed: "急诊恢复与 Medicare 成本",
      tab_sql: "SQL 数仓与数据质量",
      overview_callout: "<strong>为什么原始排名会误导决策：</strong>老龄化县（如 Butte：原始 <strong>1,580</strong> vs. 年龄性别调整后 <strong>1,311</strong>）调整前显得虚高；而年轻且高 Medi-Cal 占比县（如 San Bernardino：原始 <strong>1,128</strong> vs. 调整后 <strong>1,230</strong>）反而被低估。点击任意县查看完整对比。",
      map_title: "加州 58 县交互式地图",
      map_desc: "切换指标或点击任意县，查看可预防住院、付费方结构与慢性病负担。",
      metric_oe: "O/E 比值",
      metric_pqi: "PQI-90 住院率",
      metric_medical: "Medi-Cal 占比",
      metric_uninsured: "无医保比例",
      metric_diabetes: "糖尿病患病率",
      det_pqi_lbl: "风险调整 PQI-90 (/10万)",
      det_oe_lbl: "实际 / 预期比值 (O/E)",
      det_mc_lbl: "Medi-Cal 住院占比",
      det_pen_lbl: "HRRP 超标被罚比例",
      det_ed_lbl: "每千人急诊就诊次",
      det_diab_lbl: "成人糖尿病 / 无医保",
      det_note: "ICD-10 趋势 (2016–2024)。小样本隐私屏蔽县（Alpine、Sierra）显示为灰色，绝不补零。",
      spotlight_title: "显著高于 vs. 显著低于预期基准的县 (2024 PQI-90)",
      spotlight_desc: "已调整 Medi-Cal 占比与 SDOH 慢性病复合指数（OLS-HC3，n=56）。点击任意行可在地图高亮。",
      tbl_elevated: "显著高于预期 (O/E ≥ 1.15)",
      tbl_outperform: "显著优于预期 (O/E ≤ 0.85)",
      pqi_trend_title: "加州可预防住院趋势 (ICD-10)",
      pqi_trend_desc: "从 2016 年起算，避免 ICD-9 切换至 ICD-10 导致的人为断层。",
      oe_scatter_title: "各县实际值 vs. 预期值对比 (2024)",
      oe_scatter_desc: "位于虚线上方的县，实际住院率高于同条件 SDOH 基准。",
      sim_title: "政策减负与成本参考模拟器",
      sim_desc: "拖动滑块估算：若高于全州中位数 (862.9/10万) 的 28 个县压降一定比例超额住院，预计可减少多少住院与参考支出。",
      sim_label: "目标压降比例（针对高于全州中位数的超额部分）：",
      sim_avoided_lbl: "每年可避免住院人次",
      sim_medicare_lbl: "Medicare 支付参考额 ($24,038/次)",
      sim_hcai_lbl: "HCAI 全付费方净收入基准 (2015)",
      sim_note: "注：仅为规划参考情景，非因果 ROI 预测；实际净节省需扣除门诊与随访干预成本。",
      m1_tbl_title: "模型 1：县级风险调整回归摘要 (OLS + HC3 稳健标准误)",
      payer_title: "不同付费方：住院量占比 vs. 净收入占比",
      payer_desc: "HCAI 可比医院历史数据 (2010–2015)：公共医保承担绝大多数住院量，商业保险贡献最高收入占比。",
      hrrp_q_title: "按县 Medi-Cal 占比分组的再入院罚款率",
      hrrp_q_desc: "FY 2026 CMS HRRP：各组医院中 ERR > 1.0（被罚）指标占比。",
      m2_tbl_title: "模型 2：安全网公平性与医院属性回归 (医院聚类稳健标准误)",
      m2_tbl_desc: "主动排除 CMS 星级（避免循环过度调整）及与 Medi-Cal 高度共线性指标 (r=0.92–0.96)。",
      hosp_explorer_title: "加州医院再入院指标检索表 (FY 2026)",
      hosp_explorer_desc: "可搜索并筛选 250 家加州医院的 1,030 条未屏蔽疾病指标记录。",
      ed_chart_title: "加州急诊就诊量与转住院率 (2012–2025)",
      ed_chart_desc: "急诊总量已超过 2019 年水平，且转住院比例仍处于高位。",
      drg_chart_title: "加州前大 Medicare DRG：账单标价 vs. 实际支付",
      drg_chart_desc: "医院提交的标价通常是 Medicare 实际支付额的数倍。",
      drg_tbl_title: "加州 Medicare 住院总支出前 15 大 MS-DRG",
      drg_tbl_desc: "汇总自 272 家加州医院、410 类 MS-DRG（总支付额 $9.62B）。",
      pipe_title: "端到端数仓与分析流水线",
      pipe_desc: "在 Mac 原生复现：DuckDB SQL、Python statsmodels、LaTeX PDF 与 GitHub Pages。",
      p1_t: "10 套官方数据源",
      p1_d: "CA HCAI、CMS (HRRP/DRG/医院信息)、CDC PLACES 与加州边界 GeoJSON，共 98,502 行。",
      p2_t: "DuckDB 星型模型",
      p2_d: "县名标准化宏、6位补零 CCN、ICD-9/10 标识，5 维表 + 7 事实表 + 7 分析集市。",
      p3_t: "15 项 SQL 质检",
      p3_d: "主键唯一性、58 县完整性、98.9% 跨表匹配率，严格保留小样本隐私屏蔽标记。",
      p4_t: "生物统计建模",
      p4_d: "HC3 OLS/WLS O/E 比值、VIF 共线性诊断、医院聚类公平性回归与情景测算。",
      p5_t: "管理层交付物",
      p5_d: "中英双语看板、2 页 LaTeX 政策简报 PDF 及 9 份 Tableau 导出 CSV。",
      qa_tbl_title: "自动数据质量与隐私屏蔽审计表",
      qa_tbl_desc: "直接来自 warehouse/ca_healthcare.duckdb 中的 sql/04_data_quality_checks.sql。",
      sql_viewer_title: "查看核心 SQL 代码",
      sql_viewer_desc: "直接提取自仓库中的生产级 DuckDB SQL 脚本。",
      wh_tbl_title: "星型数仓表清单与行数",
      wh_tbl_desc: "覆盖维表、事实表、分析集市与审计结果表。",
      footer_by: "作者：Ka Wai Sit（UCSD 生物统计硕士）",
      footer_portfolio: "分析作品集",
      footer_note: "仅使用公开脱敏数据（CA HCAI、CMS、CDC PLACES）。观察性关联不代表因果效应。",
    }
  };

  const GLOSSARY = [
    { term: "PQI-90", en: "Prevention Quality Indicator #90: adult hospital admissions (diabetes, heart failure, COPD, pneumonia, etc.) that timely outpatient care may prevent.", zh: "可预防住院综合指标（如糖尿病、心衰、COPD、肺炎等），及时门诊管理可降低发生。" },
    { term: "O/E Ratio", en: "Observed-to-Expected ratio. 1.0 matches peer expectations; >1.15 means ≥15% more preventable stays than similar SDOH/Medi-Cal counties.", zh: "实际值/预期值比值。1.0 符合预期；>1.15 表示比同等社区条件高出 15% 以上。" },
    { term: "HRRP / ERR", en: "CMS Hospital Readmissions Reduction Program. Excess Readmission Ratio >1.0 flags 30-day readmissions worse than national expectations.", zh: "联邦医院再入院削减计划。ERR > 1.0 代表 30 天再入院率高于全国同条件预期并面临罚款。" },
    { term: "Medi-Cal", en: "California's Medicaid program covering low-income adults, children, pregnant individuals, and people with disabilities.", zh: "加州版 Medicaid 公共医保，主要覆盖低收入居民与残障群体。" },
    { term: "MS-DRG", en: "Medicare Severity Diagnosis Related Group: billing code classifying hospital stays by clinical condition and severity for payment.", zh: "按疾病诊断与严重程度分组的住院付费编码。" },
    { term: "SDOH", en: "Social Determinants of Health: non-medical factors like uninsured rate, food/housing insecurity, and chronic burden affecting health outcomes.", zh: "健康社会决定因素：无医保率、粮食/住房不安全等非医疗因素。" },
  ];

  const METRIC_CFG = {
    pqi_oe_ratio: {
      label_en: "O/E Ratio (Observed / Expected)",
      label_zh: "O/E 比值（实际 / 预期）",
      breaks: [0.80, 0.92, 1.05, 1.18],
      colors: ["#0E7490", "#6BB0C2", "#DCE4ED", "#E09B5A", "#B83A3A"],
      fmt: v => v == null ? "Suppressed" : `${v.toFixed(2)}×`,
    },
    pqi_overall_risk_adj_rate: {
      label_en: "Risk-Adjusted PQI-90 Rate (/100k)",
      label_zh: "风险调整 PQI-90 住院率 (/10万)",
      breaks: [680, 820, 960, 1120],
      colors: ["#0E7490", "#6BB0C2", "#DCE4ED", "#E09B5A", "#B83A3A"],
      fmt: v => v == null ? "Suppressed" : v.toFixed(1),
    },
    medi_cal_share_pct: {
      label_en: "Medi-Cal Inpatient Share (%)",
      label_zh: "Medi-Cal 住院占比 (%)",
      breaks: [18, 26, 33, 41],
      colors: ["#E0F2F7", "#8EC5D6", "#458EA8", "#1E5F7E", "#0F2942"],
      fmt: v => v == null ? "N/A" : `${v.toFixed(1)}%`,
    },
    uninsured_pct: {
      label_en: "Uninsured Adults (%)",
      label_zh: "成人无医保比例 (%)",
      breaks: [7, 10, 12.5, 15.5],
      colors: ["#E8F5EC", "#9CC8B0", "#F3D39C", "#D98D49", "#B83A3A"],
      fmt: v => v == null ? "N/A" : `${v.toFixed(1)}%`,
    },
    diabetes_pct: {
      label_en: "Adult Diabetes Prevalence (%)",
      label_zh: "成人糖尿病患病率 (%)",
      breaks: [8.0, 9.5, 11.0, 12.5],
      colors: ["#E8F5EC", "#9CC8B0", "#F3D39C", "#D98D49", "#B83A3A"],
      fmt: v => v == null ? "N/A" : `${v.toFixed(1)}%`,
    },
  };

  const fmtNum = (n, d = 0) => n == null ? "—" : Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const fmtMoney = n => n == null ? "—" : "$" + Math.round(n).toLocaleString("en-US");
  const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function colorFor(val, cfg) {
    if (val == null) return "#CBD5E1";
    for (let i = 0; i < cfg.breaks.length; i++) {
      if (val < cfg.breaks[i]) return cfg.colors[i];
    }
    return cfg.colors[cfg.colors.length - 1];
  }

  function applyLang() {
    const dict = I18N[LANG];
    document.documentElement.lang = LANG === "zh" ? "zh-Hans" : "en";
    document.querySelectorAll("[data-i18n]").forEach(el => {
      const k = el.getAttribute("data-i18n");
      if (dict[k]) el.textContent = dict[k];
    });
    document.querySelectorAll("[data-i18n-html]").forEach(el => {
      const k = el.getAttribute("data-i18n-html");
      if (dict[k]) el.innerHTML = dict[k];
    });
    document.querySelectorAll(".lang-toggle button").forEach(btn => {
      btn.classList.toggle("active", btn.dataset.lang === LANG);
    });
    renderGlossary();
    if (DATA && GEO) {
      renderMapLegend();
      updateCountyDetail(SELECTED_COUNTY);
      renderOverviewTables();
      renderModel1Summary();
      renderModel2Table();
      renderHospitalsTable();
    }
  }

  function renderGlossary() {
    const grid = document.getElementById("glossaryGrid");
    grid.innerHTML = GLOSSARY.map(g =>
      `<div class="glossary-item"><strong>${esc(g.term)}</strong>${esc(LANG === "zh" ? g.zh : g.en)}</div>`
    ).join("");
  }

  function populateTopKPIs() {
    const m = DATA.meta;
    const m2 = DATA.models.model2_hrrp_equity;
    const pg = DATA.models.model3_ed_and_scenarios.payer_gap_summary;
    const s15 = DATA.models.model3_ed_and_scenarios.cost_scenario.scenarios.find(s => s.reduction_pct === 15);
    document.getElementById("metaRecords").textContent = fmtNum(m.total_records);
    document.getElementById("metaHospitals").textContent = fmtNum(m2.n_unique_hospitals);
    document.getElementById("metaQA").textContent = `${m.qa_passed} / ${m.qa_total} PASS`;

    document.getElementById("kpiPqi").textContent = fmtNum(m.statewide_pqi90_2024, 1);
    document.getElementById("kpiPenalty").textContent = `${m2.pct_hospitals_any_penalty.toFixed(1)}%`;
    document.getElementById("kpiRatio").textContent = `${pg.commercial_to_medi_cal_ratio.toFixed(2)}×`;
    document.getElementById("kpiSavings").textContent = `$${Math.round(s15.savings_medicare_proxy_m)}M`;
  }

  // ---- Pure SVG California Choropleth Map ----
  function buildMapPaths() {
    const svg = document.getElementById("caMapSvg");
    const tip = document.getElementById("mapTooltip");
    const countyMap = new Map(DATA.counties.map(c => [c.county_name, c]));

    // Project lon/lat with cos(37°) aspect ratio
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    const cosLat = Math.cos(37.2 * Math.PI / 180);

    function walkCoords(coords, fn) {
      if (typeof coords[0] === "number") {
        fn(coords[0], coords[1]);
      } else {
        coords.forEach(c => walkCoords(c, fn));
      }
    }
    GEO.features.forEach(f => walkCoords(f.geometry.coordinates, (lon, lat) => {
      const x = lon * cosLat;
      const y = -lat;
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
    }));

    const W = 600, H = 680, pad = 16;
    const scale = Math.min((W - 2 * pad) / (maxX - minX), (H - 2 * pad) / (maxY - minY));
    const offsetX = (W - (maxX - minX) * scale) / 2;
    const offsetY = (H - (maxY - minY) * scale) / 2;

    const proj = (lon, lat) => [
      ((lon * cosLat - minX) * scale + offsetX).toFixed(1),
      ((-lat - minY) * scale + offsetY).toFixed(1),
    ];

    const ringToD = ring => ring.map((pt, i) => {
      const [x, y] = proj(pt[0], pt[1]);
      return `${i === 0 ? "M" : "L"}${x},${y}`;
    }).join("") + "Z";

    svg.innerHTML = "";
    GEO.features.forEach(feat => {
      const cname = feat.properties.name;
      const g = feat.geometry;
      let d = "";
      if (g.type === "Polygon") {
        d = g.coordinates.map(ringToD).join("");
      } else if (g.type === "MultiPolygon") {
        d = g.coordinates.map(poly => poly.map(ringToD).join("")).join("");
      }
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
        const v = rec ? rec[MAP_METRIC] : null;
        tip.innerHTML = `<strong>${esc(cname)} County</strong><br/>${esc(LANG === "zh" ? cfg.label_zh : cfg.label_en)}: <b>${cfg.fmt(v)}</b><br/>Medi-Cal: ${rec && rec.medi_cal_share_pct != null ? rec.medi_cal_share_pct.toFixed(1) + "%" : "N/A"}`;
        tip.style.opacity = "1";
      });
      path.addEventListener("mousemove", e => {
        tip.style.left = Math.min(window.innerWidth - 240, e.clientX + 14) + "px";
        tip.style.top = (e.clientY - 12) + "px";
      });
      path.addEventListener("mouseleave", () => { tip.style.opacity = "0"; });
      path.addEventListener("click", () => selectCounty(cname));
      path.addEventListener("keydown", e => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          selectCounty(cname);
        }
      });

      svg.appendChild(path);
    });
    paintMap();
    renderMapLegend();
  }

  function paintMap() {
    const cfg = METRIC_CFG[MAP_METRIC];
    const countyMap = new Map(DATA.counties.map(c => [c.county_name, c]));
    document.querySelectorAll("#caMapSvg .county-path").forEach(path => {
      const cname = path.getAttribute("data-county");
      const rec = countyMap.get(cname);
      const val = rec ? rec[MAP_METRIC] : null;
      path.setAttribute("fill", colorFor(val, cfg));
      path.classList.toggle("selected", cname === SELECTED_COUNTY);
    });
  }

  function renderMapLegend() {
    const cfg = METRIC_CFG[MAP_METRIC];
    const el = document.getElementById("mapLegend");
    const b = cfg.breaks;
    const labels = [
      `< ${b[0]}`,
      `${b[0]}–${b[1]}`,
      `${b[1]}–${b[2]}`,
      `${b[2]}–${b[3]}`,
      `≥ ${b[3]}`,
    ];
    el.innerHTML = `<span style="font-weight:600; color:var(--navy);">${esc(LANG === "zh" ? cfg.label_zh : cfg.label_en)}:</span>` +
      labels.map((l, i) => `<span class="legend-swatch"><i style="background:${cfg.colors[i]};"></i>${l}</span>`).join("") +
      `<span class="legend-swatch"><i style="background:#CBD5E1;"></i>${LANG === "zh" ? "屏蔽/无数据" : "Suppressed"}</span>`;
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
    if (c.oe_status === "Elevated Above Expected") {
      badge.classList.add("badge-crimson");
      badge.textContent = LANG === "zh" ? "高于预期" : "Above Expected";
    } else if (c.oe_status === "Outperforming Expectations") {
      badge.classList.add("badge-teal");
      badge.textContent = LANG === "zh" ? "优于预期" : "Outperforming";
    } else if (c.oe_status === "In Line with Peers") {
      badge.classList.add("badge-gray");
      badge.textContent = LANG === "zh" ? "符合预期" : "In Line w/ Peers";
    } else {
      badge.classList.add("badge-gray");
      badge.textContent = LANG === "zh" ? "小样本屏蔽" : "Suppressed";
    }

    document.getElementById("detPqi").textContent = c.pqi_overall_risk_adj_rate != null ? fmtNum(c.pqi_overall_risk_adj_rate, 1) : "Suppressed";
    document.getElementById("detOE").textContent = c.pqi_oe_ratio != null ? `${c.pqi_oe_ratio.toFixed(2)}×` : "—";
    document.getElementById("detMediCal").textContent = c.medi_cal_share_pct != null ? `${c.medi_cal_share_pct.toFixed(1)}%` : "—";
    document.getElementById("detPenalty").textContent = c.hrrp_penalized_pct != null ? `${c.hrrp_penalized_pct.toFixed(0)}% (${c.hrrp_penalized_count}/${c.hrrp_measure_count})` : "No HRRP";
    document.getElementById("detEdRate").textContent = c.ed_encounters_per_1k_pop != null ? fmtNum(c.ed_encounters_per_1k_pop, 0) : "—";
    document.getElementById("detDiabetes").textContent = `${c.diabetes_pct != null ? c.diabetes_pct.toFixed(1) + "%" : "—"} / ${c.uninsured_pct != null ? c.uninsured_pct.toFixed(1) + "%" : "—"}`;

    const summary = document.getElementById("detSummaryLine");
    if (c.pqi_overall_obs_rate != null && c.expected_pqi_rate != null) {
      summary.innerHTML = LANG === "zh"
        ? `原始住院率 <b>${c.pqi_overall_obs_rate.toFixed(1)}</b> · 预期基准 <b>${c.expected_pqi_rate.toFixed(1)}</b> · CMS 医院数 <b>${c.cms_hospital_count}</b>`
        : `Raw observed <b>${c.pqi_overall_obs_rate.toFixed(1)}</b> · Peer expected <b>${c.expected_pqi_rate.toFixed(1)}</b> · CMS hospitals <b>${c.cms_hospital_count}</b>`;
    } else {
      summary.textContent = LANG === "zh"
        ? "因人口规模极小，该县部分 PQI 指标依加州隐私规定被屏蔽。"
        : "Small-cell privacy rules suppress county PQI counts; retained as NULL rather than zero.";
    }

    // Sparkline chart (county vs statewide PQI-90)
    const series = DATA.pqi_county_series[cname] || [];
    const swSeries = DATA.pqi_statewide_trends.filter(x => x.pqi_code === 90);
    const years = swSeries.map(x => x.year);
    const cMap = new Map(series);
    const countyVals = years.map(y => cMap.has(y) ? cMap.get(y) : null);
    const swVals = swSeries.map(x => x.risk_adj_rate_per_100k);

    if (charts.spark) charts.spark.destroy();
    charts.spark = new Chart(document.getElementById("countySparkChart"), {
      type: "line",
      data: {
        labels: years,
        datasets: [
          { label: cname, data: countyVals, borderColor: "#0F2942", backgroundColor: "#0F2942", borderWidth: 2.2, pointRadius: 2.5, tension: 0.25 },
          { label: "CA Statewide", data: swVals, borderColor: "#94A3B8", borderDash: [4, 4], borderWidth: 1.5, pointRadius: 0, tension: 0.25 },
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: true, position: "bottom", labels: { boxWidth: 12, font: { size: 11 } } } },
        scales: {
          x: { grid: { display: false }, ticks: { font: { size: 10.5 } } },
          y: { grid: { color: "#E8EEF4" }, ticks: { font: { size: 10.5 } } }
        }
      }
    });
  }

  function renderOverviewTables() {
    const m1 = DATA.models.model1_county_oe;
    const mk = rows => `<thead><tr><th>${LANG === "zh" ? "县" : "County"}</th><th class="num">${LANG === "zh" ? "实际 PQI" : "Observed"}</th><th class="num">${LANG === "zh" ? "预期" : "Expected"}</th><th class="num">O/E</th></tr></thead><tbody>` +
      rows.map(r => `<tr style="cursor:pointer;" data-pick="${esc(r.county_name)}"><td><strong>${esc(r.county_name)}</strong></td><td class="num">${r.pqi_overall_risk_adj_rate.toFixed(1)}</td><td class="num">${r.expected_pqi_rate.toFixed(1)}</td><td class="num"><strong>${r.pqi_oe_ratio.toFixed(2)}×</strong></td></tr>`).join("") +
      `</tbody>`;
    const el1 = document.getElementById("tblElevated");
    const el2 = document.getElementById("tblOutperform");
    el1.innerHTML = mk(m1.biggest_elevated_oe);
    el2.innerHTML = mk(m1.top_outperformers_oe);
    [el1, el2].forEach(tbl => tbl.querySelectorAll("tr[data-pick]").forEach(tr => {
      tr.addEventListener("click", () => {
        selectCounty(tr.getAttribute("data-pick"));
        document.getElementById("caMapSvg").scrollIntoView({ behavior: "smooth", block: "center" });
      });
    }));
  }

  // ---- TAB 2: Preventable Care & Simulator ----
  function initPreventableTab() {
    const sel = document.getElementById("pqiConditionSelect");
    const conds = [];
    const seen = new Set();
    DATA.pqi_statewide_trends.forEach(r => {
      if (!seen.has(r.pqi_code)) {
        seen.add(r.pqi_code);
        conds.push({ code: r.pqi_code, label: `PQI-${r.pqi_code}: ${r.pqi_description}` });
      }
    });
    sel.innerHTML = conds.map(c => `<option value="${c.code}">${esc(c.label)}</option>`).join("");
    sel.addEventListener("change", renderPqiTrendChart);
    renderPqiTrendChart();
    renderOeScatterChart();
    renderModel1Summary();

    const slider = document.getElementById("simSlider");
    slider.addEventListener("input", updateSimulator);
    updateSimulator();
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
          { label: "Risk-Adjusted Rate (/100k)", data: rows.map(r => r.risk_adj_rate_per_100k), borderColor: "#0F2942", backgroundColor: "rgba(14,116,144,0.1)", fill: true, borderWidth: 2.3, tension: 0.25 },
          { label: "3-Yr Rolling Avg", data: rows.map(r => r.rolling_3yr_risk_adj_rate), borderColor: "#0E7490", borderDash: [5, 4], borderWidth: 1.8, pointRadius: 0, tension: 0.25 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { boxWidth: 12, font: { size: 11.5 } } } },
        scales: { x: { grid: { display: false } }, y: { grid: { color: "#E8EEF4" } } }
      }
    });
  }

  function renderOeScatterChart() {
    const valid = DATA.counties.filter(c => c.pqi_oe_ratio != null);
    const groups = {
      elevated: valid.filter(c => c.oe_status === "Elevated Above Expected"),
      normal: valid.filter(c => c.oe_status === "In Line with Peers"),
      outperform: valid.filter(c => c.oe_status === "Outperforming Expectations"),
    };
    const toPt = arr => arr.map(c => ({ x: c.expected_pqi_rate, y: c.pqi_overall_risk_adj_rate, name: c.county_name, oe: c.pqi_oe_ratio }));
    const minV = 450, maxV = 1500;
    if (charts.oeScatter) charts.oeScatter.destroy();
    charts.oeScatter = new Chart(document.getElementById("oeScatterChart"), {
      type: "scatter",
      data: {
        datasets: [
          { label: "Above Expected (O/E ≥ 1.15)", data: toPt(groups.elevated), backgroundColor: "rgba(184,58,58,0.85)", pointRadius: 6 },
          { label: "In Line w/ Peers", data: toPt(groups.normal), backgroundColor: "rgba(100,116,139,0.65)", pointRadius: 5 },
          { label: "Outperforming (O/E ≤ 0.85)", data: toPt(groups.outperform), backgroundColor: "rgba(14,116,144,0.85)", pointRadius: 6 },
          { label: "O/E = 1.0 Line", type: "line", data: [{ x: minV, y: minV }, { x: maxV, y: maxV }], borderColor: "#0F2942", borderDash: [5, 4], borderWidth: 1.4, pointRadius: 0 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { boxWidth: 10, font: { size: 11 } } },
          tooltip: {
            callbacks: {
              label: ctx => ctx.raw.name ? `${ctx.raw.name}: Obs ${ctx.raw.y.toFixed(1)} vs Exp ${ctx.raw.x.toFixed(1)} (O/E ${ctx.raw.oe.toFixed(2)}×)` : "O/E = 1.0"
            }
          }
        },
        scales: {
          x: { title: { display: true, text: "Expected PQI-90 Rate (/100k)" }, min: minV, max: 1150, grid: { color: "#E8EEF4" } },
          y: { title: { display: true, text: "Observed Risk-Adj. Rate (/100k)" }, min: minV, max: maxV, grid: { color: "#E8EEF4" } },
        }
      }
    });
  }

  function updateSimulator() {
    const pct = Number(document.getElementById("simSlider").value);
    const cs = DATA.models.model3_ed_and_scenarios.cost_scenario;
    const avoided = cs.est_excess_admissions_above_median * (pct / 100);
    const medM = avoided * cs.unit_cost_medicare_total_pmt / 1e6;
    const hcaiM = avoided * cs.unit_cost_hcai_2015_all_payer / 1e6;
    document.getElementById("simPctLabel").textContent = `${pct}%`;
    document.getElementById("simAvoided").textContent = fmtNum(Math.round(avoided));
    document.getElementById("simMedicare").textContent = `$${medM.toFixed(1)}M`;
    document.getElementById("simHcai").textContent = `$${hcaiM.toFixed(1)}M`;
  }

  function renderModel1Summary() {
    const m1 = DATA.models.model1_county_oe;
    document.getElementById("m1SubText").textContent = `n=${m1.n_counties_modeled} counties · R²=${m1.r_squared} (WLS R²=${m1.wls_r_squared}, log-OLS R²=${m1.log_ols_r_squared}) · Max VIF=${m1.sensitivity.max_vif_collapsed_model} (down from ${m1.sensitivity.max_vif_uncollapsed_4var} uncollapsed).`;
    document.getElementById("tblModel1").innerHTML =
      `<thead><tr><th>Predictor</th><th class="num">Coefficient</th><th class="num">95% CI (HC3)</th><th class="num">p-value</th><th class="num">VIF</th></tr></thead><tbody>` +
      m1.coefficients.map(c => `<tr><td>${esc(c.label)}</td><td class="num">${c.coef >= 0 ? "+" : ""}${c.coef.toFixed(2)}</td><td class="num">[${c.ci_low.toFixed(2)}, ${c.ci_high.toFixed(2)}]</td><td class="num">${c.p_value.toFixed(4)}</td><td class="num">${c.vif != null ? c.vif.toFixed(2) : "—"}</td></tr>`).join("") +
      `</tbody>`;
  }

  // ---- TAB 3: Hospitals & Payer Mix ----
  function initHospitalsTab() {
    const yrSel = document.getElementById("payerYearSelect");
    const years = [...new Set(DATA.payer_financial_gap.map(r => r.year))].sort((a, b) => b - a);
    yrSel.innerHTML = years.map(y => `<option value="${y}">${y}</option>`).join("");
    yrSel.addEventListener("change", renderPayerGapChart);
    renderPayerGapChart();
    renderHrrpQuartileChart();
    renderModel2Table();

    // Filters for Hospital Explorer
    const condSel = document.getElementById("hospConditionFilter");
    const ownSel = document.getElementById("hospOwnerFilter");
    [...new Set(DATA.hospitals_hrrp.map(h => h.condition_label))].sort().forEach(c => {
      condSel.insertAdjacentHTML("beforeend", `<option value="${esc(c)}">${esc(c)}</option>`);
    });
    [...new Set(DATA.hospitals_hrrp.map(h => h.ownership_group))].sort().forEach(o => {
      ownSel.insertAdjacentHTML("beforeend", `<option value="${esc(o)}">${esc(o)}</option>`);
    });
    ["hospSearch", "hospConditionFilter", "hospOwnerFilter", "hospPenaltyFilter"].forEach(id => {
      document.getElementById(id).addEventListener("input", () => { HOSP_PAGE = 1; renderHospitalsTable(); });
      document.getElementById(id).addEventListener("change", () => { HOSP_PAGE = 1; renderHospitalsTable(); });
    });
    document.getElementById("hospPrev").addEventListener("click", () => { if (HOSP_PAGE > 1) { HOSP_PAGE--; renderHospitalsTable(); } });
    document.getElementById("hospNext").addEventListener("click", () => { HOSP_PAGE++; renderHospitalsTable(); });
    renderHospitalsTable();
  }

  function renderPayerGapChart() {
    const yr = Number(document.getElementById("payerYearSelect").value || 2015);
    const rows = DATA.payer_financial_gap.filter(r => r.year === yr && r.payer_group !== "Indigent Programs");
    const order = ["Commercial / Private", "Medi-Cal", "Medicare"];
    const ordered = order.map(k => rows.find(r => r.payer_group === k)).filter(Boolean);
    if (charts.payerGap) charts.payerGap.destroy();
    charts.payerGap = new Chart(document.getElementById("payerGapChart"), {
      type: "bar",
      data: {
        labels: ordered.map(r => r.payer_group),
        datasets: [
          { label: "Share of Discharges (%)", data: ordered.map(r => r.discharge_share_pct), backgroundColor: "#94A3B8", borderRadius: 4 },
          { label: "Share of Net Patient Revenue (%)", data: ordered.map(r => r.revenue_share_pct), backgroundColor: "#0F2942", borderRadius: 4 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { boxWidth: 12 } },
          tooltip: {
            callbacks: {
              afterBody: items => {
                const r = ordered[items[0].dataIndex];
                return `Avg net rev/stay: ${fmtMoney(r.net_rev_per_discharge)}`;
              }
            }
          }
        },
        scales: { y: { max: 50, grid: { color: "#E8EEF4" } }, x: { grid: { display: false } } }
      }
    });
  }

  function renderHrrpQuartileChart() {
    const qs = DATA.models.model2_hrrp_equity.by_medi_cal_quartile;
    if (charts.hrrpQ) charts.hrrpQ.destroy();
    charts.hrrpQ = new Chart(document.getElementById("hrrpQuartileChart"), {
      type: "bar",
      data: {
        labels: qs.map(q => `${q.quartile.split(" ")[0]} (${q.mc_range})`),
        datasets: [{
          label: "Measures Penalized (ERR > 1.0, %)",
          data: qs.map(q => q.pct_measures_penalized),
          backgroundColor: ["#64748B", "#0E7490", "#C26D1F", "#B83A3A"],
          borderRadius: 5,
        }]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { afterLabel: ctx => `Mean ERR: ${qs[ctx.dataIndex].mean_err.toFixed(3)} · Hospitals w/ ≥1 penalty: ${qs[ctx.dataIndex].pct_hospitals_any_penalty.toFixed(1)}%` } }
        },
        scales: { y: { max: 80, title: { display: true, text: "Penalized Measures (%)" }, grid: { color: "#E8EEF4" } }, x: { grid: { display: false } } }
      }
    });
  }

  function renderModel2Table() {
    const m2 = DATA.models.model2_hrrp_equity;
    const rows = m2.logit_odds_ratios.map(lr => {
      const ols = m2.ols_coefficients.find(x => x.term === lr.term) || {};
      return `<tr>
        <td><strong>${esc(lr.label)}</strong></td>
        <td class="num">${ols.coef != null ? (ols.coef >= 0 ? "+" : "") + ols.coef.toFixed(4) : "—"}</td>
        <td class="num">${ols.p_value != null ? ols.p_value.toFixed(4) : "—"}</td>
        <td class="num"><strong>${lr.odds_ratio.toFixed(2)}×</strong></td>
        <td class="num">[${lr.ci_low.toFixed(2)}, ${lr.ci_high.toFixed(2)}]</td>
        <td class="num">${lr.p_value < 0.0001 ? "&lt;0.0001" : lr.p_value.toFixed(4)}</td>
      </tr>`;
    }).join("");
    document.getElementById("tblModel2").innerHTML =
      `<thead><tr><th>Predictor (Hospital-Clustered, n=${fmtNum(m2.n_hospital_condition_rows)} rows / ${m2.n_unique_hospitals} hospitals)</th><th class="num">ERR Shift (OLS)</th><th class="num">OLS p</th><th class="num">Penalty Odds Ratio</th><th class="num">95% CI</th><th class="num">Logit p</th></tr></thead><tbody>${rows}</tbody>`;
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
      `<thead><tr><th>Hospital</th><th>County</th><th>Ownership</th><th>Condition</th><th class="num">Star</th><th class="num">ERR</th><th>Status</th></tr></thead><tbody>` +
      (pageRows.length ? pageRows.map(h => `<tr>
        <td><strong>${esc(h.facility_name)}</strong><div style="font-size:11.5px; color:var(--muted);">${esc(h.city || "")} · CCN ${esc(h.ccn)}</div></td>
        <td>${esc(h.county_name || "—")}</td>
        <td>${esc(h.ownership_group || "—")}</td>
        <td>${esc(h.condition_label)}</td>
        <td class="num">${h.star_rating != null ? h.star_rating + "★" : "—"}</td>
        <td class="num"><strong>${h.excess_readmission_ratio.toFixed(3)}</strong></td>
        <td><span class="badge ${h.is_penalized_err ? "badge-crimson" : "badge-green"}">${h.is_penalized_err ? (LANG === "zh" ? "超标" : "Penalized") : (LANG === "zh" ? "达标" : "At/Below")}</span></td>
      </tr>`).join("") : `<tr><td colspan="7" style="text-align:center; color:var(--muted); padding:18px;">No matching hospital records.</td></tr>`) +
      `</tbody>`;

    document.getElementById("hospPageInfo").textContent = `Showing ${filtered.length ? start + 1 : 0}–${Math.min(start + HOSP_PAGE_SIZE, filtered.length)} of ${fmtNum(filtered.length)} rows (Page ${HOSP_PAGE}/${totalPages})`;
    document.getElementById("hospPrev").disabled = HOSP_PAGE <= 1;
    document.getElementById("hospNext").disabled = HOSP_PAGE >= totalPages;
  }

  // ---- TAB 4: ED Recovery & Medicare DRG ----
  function initEdTab() {
    const sel = document.getElementById("edRegionSelect");
    const regions = [...new Set(DATA.ed_recovery.map(r => r.ca_region))];
    const sorted = ["STATEWIDE", ...regions.filter(r => r !== "STATEWIDE").sort()];
    sel.innerHTML = sorted.map(r => `<option value="${esc(r)}">${esc(r === "STATEWIDE" ? "California Statewide" : r)}</option>`).join("");
    sel.addEventListener("change", renderEdChart);
    renderEdChart();
    renderDrgChartAndTable();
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
          { label: "Total ED Encounters (M)", data: rows.map(r => +(r.ed_total_encounters / 1e6).toFixed(2)), borderColor: "#0F2942", backgroundColor: "#0F2942", borderWidth: 2.3, yAxisID: "y", tension: 0.2 },
          { label: "Admit Conversion (%)", data: rows.map(r => r.admit_conversion_pct), borderColor: "#C26D1F", borderDash: [5, 4], borderWidth: 2, yAxisID: "y1", tension: 0.2 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } },
        scales: {
          x: { grid: { display: false } },
          y: { type: "linear", position: "left", title: { display: true, text: "ED Encounters (Millions)" }, grid: { color: "#E8EEF4" } },
          y1: { type: "linear", position: "right", title: { display: true, text: "Admit Conversion (%)" }, grid: { drawOnChartArea: false } },
        }
      }
    });
  }

  function renderDrgChartAndTable() {
    const top8 = DATA.top_drgs.slice(0, 8);
    if (charts.drgChart) charts.drgChart.destroy();
    charts.drgChart = new Chart(document.getElementById("drgBarChart"), {
      type: "bar",
      data: {
        labels: top8.map(d => `DRG ${d.drg_code}: ${d.drg_description.slice(0, 22)}${d.drg_description.length > 22 ? "…" : ""}`),
        datasets: [
          { label: "Avg. Submitted Charge ($)", data: top8.map(d => d.wavg_submitted_charge), backgroundColor: "#CBD5E1", borderRadius: 3 },
          { label: "Avg. Medicare Payment ($)", data: top8.map(d => d.wavg_medicare_payment), backgroundColor: "#0E7490", borderRadius: 3 },
        ]
      },
      options: {
        indexAxis: "y",
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } },
        scales: {
          x: { ticks: { callback: v => "$" + Math.round(v / 1000) + "k" }, grid: { color: "#E8EEF4" } },
          y: { grid: { display: false }, ticks: { font: { size: 11 } } }
        }
      }
    });

    document.getElementById("tblDrg").innerHTML =
      `<thead><tr><th>Rank</th><th>MS-DRG</th><th class="num">Discharges</th><th class="num">Total Medicare Spend</th><th class="num">Avg. Charge</th><th class="num">Avg. Medicare Pay</th><th class="num">Charge/Pay</th></tr></thead><tbody>` +
      DATA.top_drgs.map(d => `<tr>
        <td>#${d.payment_rank}</td>
        <td><strong>${esc(d.drg_code)}</strong> · ${esc(d.drg_description)}</td>
        <td class="num">${fmtNum(d.total_discharges)}</td>
        <td class="num"><strong>$${(d.total_medicare_payments / 1e6).toFixed(1)}M</strong></td>
        <td class="num">${fmtMoney(d.wavg_submitted_charge)}</td>
        <td class="num">${fmtMoney(d.wavg_medicare_payment)}</td>
        <td class="num">${d.charge_to_medicare_ratio != null ? d.charge_to_medicare_ratio.toFixed(1) + "×" : "—"}</td>
      </tr>`).join("") + `</tbody>`;
  }

  // ---- TAB 5: SQL Warehouse & Data Quality ----
  function initSqlTab() {
    const qaPassed = DATA.qa_audit.filter(q => q.status === "PASS").length;
    document.getElementById("qaPassBadge").textContent = `${qaPassed} / ${DATA.qa_audit.length} PASS`;
    document.getElementById("tblQA").innerHTML =
      `<thead><tr><th>ID</th><th>Category</th><th>Audit Check</th><th>Observed</th><th>Expected</th><th>Status</th></tr></thead><tbody>` +
      DATA.qa_audit.map(q => `<tr>
        <td style="font-family:var(--font-mono); font-size:12px;">${esc(q.check_id)}</td>
        <td>${esc(q.category)}</td>
        <td>${esc(q.check_name)}</td>
        <td class="tabular">${esc(q.observed_value)}</td>
        <td class="tabular" style="color:var(--muted);">${esc(q.expected_value)}</td>
        <td><span class="badge ${q.status === "PASS" ? "badge-green" : "badge-amber"}">${esc(q.status)}</span></td>
      </tr>`).join("") + `</tbody>`;

    document.getElementById("tblWarehouse").innerHTML =
      `<thead><tr><th>Table</th><th>Layer</th><th class="num">Rows</th></tr></thead><tbody>` +
      DATA.warehouse_tables.map(t => `<tr><td style="font-family:var(--font-mono); font-size:12px;">${esc(t.table)}</td><td><span class="badge badge-gray">${esc(t.layer)}</span></td><td class="num">${fmtNum(t.rows)}</td></tr>`).join("") +
      `</tbody>`;

    const pills = document.getElementById("sqlTabPills");
    pills.innerHTML = DATA.sql_showcase.map((s, i) => `<button class="pill ${i === 0 ? "active" : ""}" data-sql="${esc(s.id)}">${esc(s.file.split("/")[1])}</button>`).join("");
    const showSql = id => {
      const s = DATA.sql_showcase.find(x => x.id === id);
      if (!s) return;
      document.getElementById("sqlNote").innerHTML = `<strong>${esc(s.title)}</strong> — ${esc(s.note)}`;
      document.getElementById("sqlCodeBlock").textContent = s.code;
      pills.querySelectorAll("button").forEach(b => b.classList.toggle("active", b.dataset.sql === id));
    };
    pills.querySelectorAll("button").forEach(b => b.addEventListener("click", () => showSql(b.dataset.sql)));
    showSql(DATA.sql_showcase[0].id);
  }

  // ---- Navigation & Wiring ----
  function wireUI() {
    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach(b => {
          const active = b.dataset.tab === target;
          b.classList.toggle("active", active);
          b.setAttribute("aria-selected", active ? "true" : "false");
        });
        document.querySelectorAll(".tab-panel").forEach(p => {
          p.classList.toggle("active", p.id === `panel-${target}`);
        });
        // Trigger chart resize cleanly when tabs reveal hidden canvas
        Object.values(charts).forEach(ch => ch && ch.resize && ch.resize());
      });
    });

    document.querySelectorAll("#mapMetricPills .pill").forEach(btn => {
      btn.addEventListener("click", () => {
        MAP_METRIC = btn.dataset.metric;
        document.querySelectorAll("#mapMetricPills .pill").forEach(b => b.classList.toggle("active", b.dataset.metric === MAP_METRIC));
        paintMap();
        renderMapLegend();
      });
    });

    document.querySelectorAll(".lang-toggle button").forEach(btn => {
      btn.addEventListener("click", () => { LANG = btn.dataset.lang; applyLang(); });
    });

    document.getElementById("glossaryToggleBtn").addEventListener("click", () => {
      document.getElementById("glossaryDrawer").classList.toggle("open");
    });
  }

  async function boot() {
    wireUI();
    renderGlossary();
    const [dRes, gRes] = await Promise.all([
      fetch("data/dashboard_payload.json"),
      fetch("data/ca_counties.geojson"),
    ]);
    DATA = await dRes.json();
    GEO = await gRes.json();

    populateTopKPIs();
    buildMapPaths();
    updateCountyDetail(SELECTED_COUNTY);
    renderOverviewTables();
    initPreventableTab();
    initHospitalsTab();
    initEdTab();
    initSqlTab();
    applyLang();
  }

  window.addEventListener("DOMContentLoaded", () => {
    boot().catch(err => {
      console.error("Dashboard load error:", err);
      document.querySelector(".container").insertAdjacentHTML(
        "afterbegin",
        `<div class="callout amber"><strong>Could not load dashboard data.</strong> Serve this directory via HTTP (e.g. GitHub Pages or <code>python3 -m http.server</code>) rather than opening <code>file://</code> directly.</div>`
      );
    });
  });
})();
