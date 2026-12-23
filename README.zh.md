# 加州医疗利用率、质量与公平性分析平台 (v2)

<p align="right"><strong>中文</strong> · <a href="./README.md">English</a></p>

**[打开在线中英双语看板](https://ksitcode00.github.io/ca-healthcare-pulse/)** · **[Tableau Public 看板](https://public.tableau.com/app/profile/ka.wai.sit/viz/CaliforniaHealthcarePulse/CaliforniaHealthcarePulse)** · **[在线 dbt 血缘与文档](https://ksitcode00.github.io/ca-healthcare-pulse/dbt-docs/)** · **[下载 2 页政策简报 (PDF)](docs/CA_Healthcare_Policy_Brief.pdf)** · **[分析方法说明](docs_meta/methodology.md)**

![California Healthcare Pulse v2 dashboard](figures/dashboard_preview.png)

## 30 秒看懂 v2 升级成果

- **规模与工程规范：** 用 **DuckDB SQL + `dbt-duckdb`** 整合 **14 套加州与联邦官方公开脱敏数据（117,265 行）**，通过官方 `ELMS-ASPEN-OSHPD` 对照表实现 **CMS HRRP ↔ HCAI 医院级 100.0% 匹配（277/277 家）**；通过 **18/18 项 SQL 质检** 与 **16/16 项 dbt 自动测试**（并真实拦截 6 家 2024 年并购分期申报医院，按 `OSHPD_ID` 正确汇总）。
- **核心发现：**
  1. **经验贝叶斯（EB）收缩 + 漏斗图：** 调整 Medi-Cal 占比、SDOH 复合指数与医生密度后（`max VIF = 3.63`），收缩小县噪声并识别出 **14 个真正高异常县 (`EB O/E ≥ 1.15`)**、**17 个优于预期县 (`EB O/E ≤ 0.85`)**。
  2. **2024 年医院运营利润率承压：** `362` 家可比医院中，公共医保承担 **75.0%** 住院量但仅贡献 **59.2%** 净收入（商保单次住院+门诊综合净收入是 Medi-Cal 的 **2.04×**）。高 Medi-Cal 四分位医院中位数运营利润率为 **−0.1%（50% 处于亏损）**。
  3. **医院级再入院公平性与旧金山双院对比：** 医院自身 2024 Medi-Cal 占比每高 **+10 pp**，HRRP 被罚几率达 **1.22× (`p = 0.0004`)**；营利性较非营利性为 **1.95× (`p = 0.0003`)**。同在旧金山：**UCSF**（29.7% Medi-Cal，`+4.4%` / `+$272.9M`，ERR `0.976`）对比 **Zuckerberg 旧金山总医院**（52.4% Medi-Cal，`−38.6%` / `−$394.3M`，ERR `1.108`，5/5 超标）。
  4. **2016–2024 纵向面板（MixedLM / DiD）与净 ROI 模拟器：** 519 个县-年观测显示 2023–24 可预防住院率较疫前低 **−213.8/10万 (`p < 0.001`)**，但退保期高低 Medi-Cal 县 DiD 交互项不显著（`−35.3`, `p = 0.403`）。

## 架构与数据血缘图

```mermaid
flowchart LR
    S["14 套官方数据源 (117,265 行)"] --> D1["DuckDB SQL 星型数仓 (18/18 质检 PASS)"]
    D1 --> DBT["dbt-duckdb (5 模型 / 16/16 测试 PASS)"]
    DBT --> DOC["静态 dbt 血缘文档 (GitHub Pages)"]
    D1 --> M["生物统计建模 (EB 漏斗图 / MixedLM / DiD / HRRP)"]
    M --> W["中英双语交互看板 + 净 ROI 模拟器"]
    M --> P["2 页 LaTeX 政策简报 PDF"]
    D1 --> T["在线 Tableau Public 看板 (.xlsx & 11 份 CSV)"]
```

## 一键复现与测试

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_all.py
cd dbt_project && ../.venv/bin/dbt run --profiles-dir . && ../.venv/bin/dbt test --profiles-dir . && cd ..
.venv/bin/pytest -v tests/ && node --test tests/test_frontend.mjs
```
