# Root-Cause Analysis: Q4 2025 Realized Revenue Decline

## Executive Summary

Between **October and December 2025**, average monthly realized net revenue fell from **₹2,728,170** (Jan–Sep baseline) to **₹1,623,662**, a decline of **₹1,104,508/month (-40.5%)**.

Decomposing the metric shows **both lower order volume (-16.6%) and lower AOV (-26.2%)** contributed to the decline. Structured segmentation reveals this was **not** a company-wide demand slowdown — it was concentrated in **`West` region** and the **`Electronics` category**, closely tied to rising delivery delays and return/cancellation rates.

## Top-Level Decomposition (Oct–Dec vs. Jan–Sep Monthly Avg)

| Metric | Jan–Sep Baseline | Oct–Dec Drop Period | Change |
|---|---:|---:|---:|
| Realized Revenue / Month | ₹2,728,170 | ₹1,623,662 | **-40.5%** |
| Completed Orders / Month | 692.9 | 558.7 | -19.4% |
| Total Orders Placed / Month | 732.7 | 611.0 | -16.6% |
| Average Order Value (AOV) | ₹3,937 | ₹2,906 | -26.2% |
| Return + Cancellation Rate | 5.43% | 8.57% | +3.14 pp |
| Avg Delivery Time | 3.5 days | 4.3 days | +0.8 days |

## Segmented Findings

### 1. By Region — Concentration in `West`

| Region | Baseline Rev/Mo | Drop Rev/Mo | % Change | Share of Drop | Delivery (Base → Q4) | Issue Rate (Base → Q4) |
|---|---:|---:|---:|---:|---:|---:|
| **West** | ₹814,953 | ₹183,932 | -77.4% | 57.1% | 3.4d → 8.9d | 5.8% → 18.4% |
| **South** | ₹744,147 | ₹520,523 | -30.1% | 20.2% | 3.5d → 3.4d | 5.1% → 7.7% |
| **North** | ₹689,600 | ₹505,190 | -26.7% | 16.7% | 3.5d → 3.5d | 5.1% → 6.0% |
| **East** | ₹479,469 | ₹414,017 | -13.7% | 5.9% | 3.5d → 3.6d | 5.7% → 6.5% |

> **Evidence:** `West` region alone dropped **-77.4%** (₹631,021/month), accounting for **57.1%** of total net loss. During the same window, `West` average delivery time jumped from **3.4 to 8.9 days**, while its return/cancellation rate surged from **5.8% to 18.4%**.

### 2. By Category — Sharp Contraction in `Electronics`

| Category | Baseline Rev/Mo | Drop Rev/Mo | % Change | Orders % Change | AOV % Change |
|---|---:|---:|---:|---:|---:|
| **Electronics** | ₹1,728,547 | ₹739,203 | -57.2% | -49.2% | -7.9% |
| **Home & Kitchen** | ₹495,095 | ₹424,391 | -14.3% | -10.0% | -3.6% |
| **Apparel** | ₹319,127 | ₹284,047 | -11.0% | -6.8% | -3.1% |
| **Accessories** | ₹134,958 | ₹121,568 | -9.9% | -5.9% | -1.2% |
| **Stationery** | ₹50,443 | ₹54,453 | +7.9% | +7.1% | +5.2% |

> **Evidence:** `Electronics` dropped **-57.2%** (-49.2% order volume), pulling overall company AOV down because low-ticket categories (`Accessories`, `Stationery`) grew as a share of orders.

### 3. By Customer Type — First-Time Orders & Mix-Shift AOV Drag

| Customer Type | Baseline Rev/Mo | Drop Rev/Mo | % Change | Orders % Change |
|---|---:|---:|---:|---:|
| **Returning** | ₹1,507,746 | ₹1,161,769 | -22.9% | +5.0% |
| **New** | ₹1,220,424 | ₹461,892 | -62.2% | -44.7% |

> **Evidence:** Repeat-customer order volume held steady (**+5.0%**), whereas **New** customer orders fell **-44.7%**. Both groups saw AOV drop ~24–29% because of reduced `Electronics` share.

## Recommended Actions

1. **Audit West-Region Fulfilment SLA Immediately:** Engage regional logistics partners to restore delivery times from ~9 days back to the 3–4 day baseline, directly targeting the spike in cancellations/returns.
2. **Resolve Electronics Inventory / Supplier Bottlenecks:** Prioritise replenishment and safety-stock buffers for high-ticket Electronics SKUs that drove the mix-shift AOV drop.
3. **Run Targeted Win-Back for Returning West Customers:** Offer fee waivers or priority shipping vouchers (instead of blanket discounts, which already increased in West without stopping the drop).
4. **Add Automated Weekly Early-Warning Alerts:** Track `West` delivery days, return rate, and `Electronics` order volume separately in the executive dashboard so future drops are flagged in Week 1 rather than after Q4 close.

## Investigation Artifacts

- `01_monthly_revenue_trend.png` — Headline KPI trend & drop window
- `02_region_category_impact.png` — Regional and category comparison
- `03_operational_drivers.png` — Fulfilment latency & return/cancel rates
- `04_region_category_heatmap.png` — Region × Category impact matrix
