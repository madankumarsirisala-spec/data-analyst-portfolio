# Madan Kumar Sale — Data Analyst Portfolio

**Entry-Level Data Analyst** · **SQL** · **Python** · **Power BI** · **Excel**  
Bengaluru, Karnataka (Open to Remote & UK-Aligned Shifts) · `madankumar.sirisala@gmail.com` · +91 6281427986  
**Live Portfolio:** [madankumarsirisala-spec.github.io/data-analyst-portfolio](https://madankumarsirisala-spec.github.io/data-analyst-portfolio/)

> Detail-oriented Mechanical Engineering graduate (`B.Tech, 2021 — KSRM College of Engineering`) applying SQL, Python, and Power BI to data reconciliation, exception flagging, root-cause analysis, KPI dashboarding, and automated reporting.

---

## Featured Projects

### 1. [Data Validation and Report Automation](projects/01-data-validation-report-automation/)
**Skills:** `SQL (CTEs, Joins, Window Functions)` · `Python (Pandas, OpenPyXL, Matplotlib)` · `Data Quality`

Reconciled two related operational datasets (`orders_erp.csv` vs. `payments_gateway.csv`) to detect mismatches, duplicate records, missing mandatory fields, orphan settlements, currency mismatches, and status conflicts — then automated a recurring multi-format summary report.

- **Key Result:** Evaluated **1,215 unique orders** → **85.68% clean match rate**, flagging **174 exceptions** (**100 High-severity**) across 10 rule categories.
- **Deliverables:** [SQL Reconciliation Checks](projects/01-data-validation-report-automation/sql/02_reconciliation_checks.sql) · [Python Pipeline](projects/01-data-validation-report-automation/src/run_reconciliation.py) · [Excel Workbook](projects/01-data-validation-report-automation/reports/reconciliation_report.xlsx) · [HTML Report](projects/01-data-validation-report-automation/reports/reconciliation_report.html)

---

### 2. [Metric Drop Root-Cause Analysis](projects/02-metric-drop-root-cause-analysis/)
**Skills:** `Python (Pandas, NumPy, Matplotlib)` · `Segmentation` · `Executive Reporting`

Investigated a **-40.5% decline** in Q4 2025 monthly realized net revenue (`₹27.28L → ₹16.24L`), decomposing the drop into volume vs. AOV and segmenting across region, category, customer type, and fulfilment latency.

- **Key Result:** Isolated **West region (-77.4% revenue, 8.9d delivery time, 18.4% return/cancel rate)** and **Electronics (-57.2% revenue, -49.2% orders)** as the primary drivers, separating real operational issues from healthy baseline segments.
- **Deliverables:** [Analysis Script](projects/02-metric-drop-root-cause-analysis/src/root_cause_analysis.py) · [Executive Summary Report](projects/02-metric-drop-root-cause-analysis/reports/root_cause_report.md) · [HTML Report](projects/02-metric-drop-root-cause-analysis/reports/root_cause_report.html)

---

### 3. [E-commerce Sales KPI Dashboard](projects/03-ecommerce-sales-kpi-dashboard/)
**Skills:** `SQL (Views, LAG, RANK)` · `Power BI (Star Schema, DAX)` · `Interactive Dashboard`

Modeled a star-schema e-commerce dataset (`7,760` orders, `7,484` shipments, `1,600` customers, `40` products) to compute order volume, net revenue, AOV, repeat-customer rate, and carrier delivery delays — paired with a complete Power BI DAX kit and a browser-ready interactive dashboard.

- **Key Result:** **₹1.84 Cr net revenue**, **₹2,589 AOV**, **32.5% gross margin**, **86.4% repeat-customer rate**, and surfaced `Ecom Express — East` as the top delay hotspot (**40.3% late**).
- **Deliverables:** [SQL KPI Queries](projects/03-ecommerce-sales-kpi-dashboard/sql/01_kpi_queries.sql) · [DAX Measures](projects/03-ecommerce-sales-kpi-dashboard/powerbi/dax_measures.dax) · [Power BI Setup Guide](projects/03-ecommerce-sales-kpi-dashboard/powerbi/powerbi_setup_guide.md) · [Interactive Dashboard](projects/03-ecommerce-sales-kpi-dashboard/dashboard/interactive_dashboard.html)

---

## Technical Skills

| Area | Tools & Concepts |
|---|---|
| **Data Querying** | SQL (Joins, CTEs, Window Functions, Aggregations, Views, SQLite) |
| **Programming & Analysis** | Python, Pandas, NumPy, Matplotlib, OpenPyXL |
| **Visualisation & Reporting** | Power BI (Star Schema, DAX, Conditional Formatting), Microsoft Excel |
| **Data Quality** | Data validation, reconciliation, exception identification, root-cause analysis, automated reporting |
| **Productivity** | Microsoft Word, PowerPoint, Outlook, Git / GitHub |

---

## Repository Structure

```text
data-analyst-portfolio/
├── index.html                                     # GitHub Pages portfolio showcase
├── README.md                                      # Portfolio overview
├── requirements.txt                               # Python dependencies
└── projects/
    ├── 01-data-validation-report-automation/      # SQL + Python reconciliation pipeline
    ├── 02-metric-drop-root-cause-analysis/        # Python root-cause investigation
    └── 03-ecommerce-sales-kpi-dashboard/          # SQL + Power BI KPI dashboard
```

## Quick Start

```bash
pip install -r requirements.txt

# Project 01
python projects/01-data-validation-report-automation/src/run_reconciliation.py

# Project 02
python projects/02-metric-drop-root-cause-analysis/src/root_cause_analysis.py

# Project 03
python projects/03-ecommerce-sales-kpi-dashboard/src/build_dashboard.py
```

---

## Contact

- **Email:** madankumar.sirisala@gmail.com
- **Phone:** +91 6281427986
- **Location:** Bengaluru, Karnataka, India (Open to Remote)
