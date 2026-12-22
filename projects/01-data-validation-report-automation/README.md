# Data Validation and Report Automation

**Tech Stack:** SQL (SQLite / ANSI SQL — CTEs, Joins, Window Functions, Aggregations) · Python (Pandas, NumPy, Matplotlib, OpenPyXL)

## Business Problem

Finance and operations teams routinely reconcile internal **ERP order records** against external **payment gateway settlement exports**. Doing this manually in spreadsheets is slow, error-prone, and misses subtle issues such as duplicate webhooks, fee-netted settlements, missing mandatory fields, or cancelled orders that remain settled.

This project builds an **automated, repeatable SQL + Python workflow** that reconciles both datasets, flags every exception with a severity level, and produces an executive summary report ready for daily or weekly operational review.

## What This Project Does

1. **Reconciles Two Related Datasets** (`data/orders_erp.csv` vs. `data/payments_gateway.csv`) using SQL `LEFT JOIN` / `UNION ALL` (full outer join pattern), CTEs, and window functions (`COUNT(*) OVER`, `ROW_NUMBER() OVER`).
2. **Flags 10 Distinct Exception Types** across `High`, `Medium`, and `Low` severity:
   - `MISSING_IN_GATEWAY` — ERP order missing from payment gateway settlements
   - `ORPHAN_IN_GATEWAY` — Gateway settlement with no matching ERP order
   - `DUPLICATE_ERP_RECORD` / `DUPLICATE_GATEWAY_RECORD` — Duplicate `order_id` rows
   - `AMOUNT_MISMATCH` — Variance > ₹0.01 between order amount and settled amount
   - `CURRENCY_MISMATCH` — Conflicting currency codes across sources
   - `STATUS_CONFLICT` — ERP marked `Cancelled` while gateway shows `Settled`
   - `MISSING_ERP_FIELD` / `MISSING_GATEWAY_FIELD` — Blank/null mandatory fields
   - `DATE_SEQUENCE_ANOMALY` — Settlement date earlier than order date
3. **Automates Recurring Reporting** via a single Python command generating:
   - `reports/reconciliation_report.xlsx` — Multi-sheet workbook (`Executive_KPIs`, `Exception_Summary`, `Exception_Log`, `High_Severity_Queue`)
   - `reports/reconciliation_report.html` — Styled stakeholder-ready summary report
   - `reports/reconciliation_summary.md` — Concise Markdown summary
   - `reports/exception_log.csv` & `reports/exception_summary.csv`
   - `reports/exceptions_by_type.png` & `reports/reconciliation_overview.png`

## Latest Run Results

| Metric | Value |
|---|---:|
| Unique Orders Evaluated | 1,215 |
| Cleanly Reconciled Orders | 1,041 (**85.68%**) |
| Orders Flagged with Exceptions | 174 |
| Total Exception Flags Raised | 174 |
| High-Severity Flags | 100 |

### Exception Breakdown

| Exception Type | Severity | Count | Abs Variance (INR) |
|---|---|---:|---:|
| `DUPLICATE_GATEWAY_RECORD` | High | 18 | ₹0.00 |
| `MISSING_IN_GATEWAY` | High | 18 | ₹167,785.75 |
| `DUPLICATE_ERP_RECORD` | High | 16 | ₹0.00 |
| `ORPHAN_IN_GATEWAY` | High | 15 | ₹73,286.56 |
| `AMOUNT_MISMATCH` | High | 14 | ₹6,893.36 |
| `CURRENCY_MISMATCH` | High | 14 | ₹0.00 |
| `STATUS_CONFLICT` | High | 5 | ₹0.00 |
| `AMOUNT_MISMATCH` | Medium | 26 | ₹3,105.91 |
| `MISSING_ERP_FIELD` | Medium | 22 | ₹34,386.87 |
| `MISSING_GATEWAY_FIELD` | Medium | 16 | ₹39,023.86 |
| `DATE_SEQUENCE_ANOMALY` | Low | 10 | ₹0.00 |

## Visual Outputs

![Data Quality Exceptions by Type & Severity](reports/exceptions_by_type.png)

![Overall Reconciliation Health & Regional Distribution](reports/reconciliation_overview.png)

## Project Structure

```text
01-data-validation-report-automation/
├── data/
│   ├── generate_data.py          # Reproducible ERP & gateway dataset generator
│   ├── orders_erp.csv            # Source A: ERP orders (1,216 rows)
│   └── payments_gateway.csv      # Source B: Gateway settlements (1,215 rows)
├── sql/
│   ├── 01_schema.sql             # Table schemas and indexes
│   └── 02_reconciliation_checks.sql  # CTEs, joins, window functions & exception view
├── src/
│   └── run_reconciliation.py     # End-to-end automated pipeline & report generator
└── reports/                      # Generated Excel, HTML, Markdown, CSV & PNG outputs
```

## How to Run

```bash
# Regenerate sample datasets (optional — CSVs are already included)
python data/generate_data.py

# Run the automated reconciliation & reporting workflow
python src/run_reconciliation.py
```

## Key Takeaways

- Reduces repetitive manual spreadsheet reconciliation to a single reproducible command.
- Separates **data validation logic in SQL** from **report automation in Python**, making business rules easy to audit and maintain.
- Prioritises high-severity financial exposures first (`MISSING_IN_GATEWAY`, `ORPHAN_IN_GATEWAY`, duplicates, and cancelled-but-settled transactions).
