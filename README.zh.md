# 加州医疗利用率、质量与公平性分析平台 (California Healthcare Pulse)

<p align="right"><strong>中文</strong> · <a href="./README.md">English</a></p>

**[打开在线中英双语看板](https://ksitcode00.github.io/ca-healthcare-pulse/)** · **[下载 2 页政策简报 (PDF)](docs/CA_Healthcare_Policy_Brief.pdf)** · **[分析方法说明](docs_meta/methodology.md)**

## 30 秒看懂这个项目

- **解决什么问题：** 医疗与政府部门直接比较“原始住院率”或“原始再入院率”，容易把社区本身的贫困、老龄化和慢性病负担误判为医院管理问题。
- **做了什么：** 用 **DuckDB SQL** 整合 **10 套加州与联邦官方公开脱敏数据（98,502 行）**，搭建星型数据仓库（5 维表 + 7 事实表 + 7 分析集市），通过 **15/15 项自动化 SQL 数据质量与隐私屏蔽校验**，结合生物统计风险调整模型、2 页 LaTeX 政策简报 PDF 与交互式中英双语看板。
- **3 个核心发现：**
  1. **原始排名会误导：** 经年龄/性别调整后，老龄化县 Butte 住院率从 `1,580` 降至 `1,311`，而年轻且高 Medi-Cal 占比的 San Bernardino 则从 `1,128` 升至 `1,230`。再调整 Medi-Cal 占比与 SDOH 慢性病复合指数后（`n = 56`），仍有 **16 个县高于预期 ≥15% (`O/E ≥ 1.15`)**、**18 个县优于预期 ≥15% (`O/E ≤ 0.85`)**。
  2. **高 Medi-Cal 医院更易受再入院罚款：** FY 2026 CMS HRRP 中 **89.6%** 的评估医院至少有一项指标超标（`ERR > 1.0`）。县 Medi-Cal 占比每高 **10 个百分点**，ERR 平均高出 **+0.0153 (`p = 0.0010`)**，被罚几率达 **1.69 倍 (`95% CI [1.33, 2.16]`)**；营利性医院较非营利性医院被罚几率高 **1.97 倍 (`p = 0.0001`)**。
  3. **急诊量超疫前且收入差显著：** 2025 年加州急诊量达 **1,545 万次（较 2019 年 +4.0%）**，转住院比例从 **13.51%** 升至 **14.39%**。2015 年 HCAI 基准显示，商业保险单次住院净收入（**$48,745**）是 Medi-Cal（**$25,823**）的 **1.89 倍**。若 28 个超中位数县压降 15% 超额可预防住院（`5,601` 人次），对应参考支出约 **$1.346 亿（Medicare 代理）– $1.719 亿（HCAI 2015 基准）**。

![Observed vs. Expected Preventable Hospitalizations](figures/fig1_observed_vs_expected_pqi.png)

## 一键复现与测试

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_all.py
.venv/bin/pytest -v tests/
node --test tests/test_frontend.mjs
```

所有数据均来自官方公开脱敏源（CA HCAI、CMS、CDC PLACES），观察性关联不代表因果效应。
