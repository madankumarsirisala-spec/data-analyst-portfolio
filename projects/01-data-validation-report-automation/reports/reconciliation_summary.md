# Automated Reconciliation Summary Report

**Run Timestamp:** 2026-12-22 06:34 IST  
**Sources Reconciled:** `orders_erp.csv` (ERP Ledger) vs. `payments_gateway.csv` (Payment Gateway)  

## Executive KPIs

| Metric | Value |
|---|---|
| Total ERP Rows | 1,216 |
| Total Gateway Rows | 1,215 |
| Unique Orders Evaluated | 1,215 |
| Cleanly Reconciled Orders | 1,041 |
| Clean Match Rate | **85.68%** |
| Orders Flagged with Exceptions | 174 |
| Total Exception Flags Raised | 174 |
| High-Severity Flags | 100 |
| ERP Total Order Value | ₹8,981,173.28 |
| Gateway Total Settled Value | ₹8,894,095.24 |
| Net Variance (Gateway - ERP) | ₹-87,078.04 |

## Exception Breakdown

| Exception Type | Severity | Flag Count | Total Abs Variance (INR) |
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

## Recommended Operational Actions

1. **Resolve High-Severity Unmatched & Orphan Records First:** Investigate `MISSING_IN_GATEWAY` and `ORPHAN_IN_GATEWAY` items with Finance Ops to eliminate unrecorded revenue or unlinked settlements.
2. **Deduplicate Upstream Feeds:** Enforce unique constraints on `order_id` in the ERP export job and add idempotency checks for payment gateway webhook retries.
3. **Correct Fee-Netting & Currency Mapping:** Review `AMOUNT_MISMATCH` and `CURRENCY_MISMATCH` exceptions where gateway fees were netted prior to gross settlement reporting.
4. **Tighten Mandatory Field Validation:** Block export rows with blank `customer_id`, `order_date`, `order_amount`, or `settlement_date` at source ingestion.
