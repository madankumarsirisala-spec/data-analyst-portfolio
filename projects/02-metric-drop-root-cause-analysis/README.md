# Metric Drop Root-Cause Analysis

**Tech Stack:** Python (Pandas, NumPy, Matplotlib) · Structured Investigation & Executive Reporting

## Business Problem

Realized monthly net revenue fell sharply during **Q4 2025 (Oct–Dec)** compared with the **Jan–Sep 2025 baseline**. Rather than guessing or reacting with blanket discounts, this project conducts a structured, evidence-based root-cause investigation to pinpoint *where*, *why*, and *which segments* drove the drop.

## Investigation Framework

1. **Quantify the Headline Drop** — Compare monthly average realized net revenue (Completed orders only) in Oct–Dec vs. Jan–Sep.
2. **Decompose the Metric** — Split revenue change into **Order Volume** vs. **Average Order Value (AOV)** vs. **Cancellation/Return Rate**.
3. **Segment Across Dimensions** — Cut the data by **Region**, **Category**, **Customer Type (`New` vs `Returning`)**, and **Sales Channel**.
4. **Validate Operational Signals** — Cross-check delivery times, discount rates, and return/cancellation spikes to separate correlation from noise.
5. **Deliver Actionable Recommendations** — Translate findings into prioritised, measurable actions for operations and merchandising teams.

## Key Findings

| Metric | Jan–Sep Baseline | Oct–Dec Drop Period | Change |
|---|---:|---:|---:|
| Realized Revenue / Month | ₹27,28,170 | ₹16,23,662 | **-40.5%** |
| Total Orders / Month | 732.7 | 611.0 | -16.6% |
| Average Order Value (AOV) | ~₹3,936 | ~₹2,906 | -26.2% |

1. **Primary Regional Driver — `West` Region (-77.4%):**
   - Monthly realized revenue in `West` collapsed from **₹8.15L to ₹1.84L**.
   - During the same window, `West` average delivery time jumped from **~3.5 days to 8.9 days**, while return + cancellation rate surged to **18.4%** (vs. ~6–7.7% in other regions).
2. **Primary Category Driver — `Electronics` (-57.2%):**
   - `Electronics` order volume dropped **-49.2%**, shifting overall revenue mix toward lower-ticket categories (`Accessories`, `Stationery`).
   - This mix shift explains why AOV fell ~26% across the business even though unit prices did not drop.
3. **Customer Segment Check (`New` vs. `Returning`):**
   - Repeat-customer order volume held slightly positive (**+5.0%**), whereas first-time `New` customer orders fell **-44.7%** and absorbed the steepest conversion hit.
   - Both groups lost 24–29% in AOV due to the reduced `Electronics` mix.

## Visual Outputs

![Monthly Realized Net Revenue Trend](reports/01_monthly_revenue_trend.png)

![Region and Category Impact](reports/02_region_category_impact.png)

![Fulfilment Latency & Return/Cancel Rate Signals](reports/03_operational_drivers.png)

![Region x Category Heatmap](reports/04_region_category_heatmap.png)

## Project Structure

```text
02-metric-drop-root-cause-analysis/
├── data/
│   ├── generate_data.py           # Reproducible 2025 customer & sales dataset generator
│   ├── customers.csv              # 3,900 customers with signup cohorts
│   └── sales_orders.csv           # 8,427 orders across 12 months
├── src/
│   └── root_cause_analysis.py     # Pandas/NumPy/Matplotlib segmentation & reporting pipeline
└── reports/
    ├── root_cause_report.md       # Concise executive summary report
    ├── root_cause_report.html     # Visual standalone report
    ├── *.csv                      # Monthly & segmented summary tables
    └── *.png                      # 4 diagnostic charts
```

## How to Run

```bash
# Regenerate sample datasets (optional)
python data/generate_data.py

# Run the root-cause analysis and produce all charts & reports
python src/root_cause_analysis.py
```

## Recommended Actions

1. **Fix `West` Fulfilment SLA First:** Bring average delivery times back from 8.9 days to ~3.5 days to eliminate the 18.4% return/cancellation spike.
2. **Replenish High-Ticket `Electronics` Stock:** Address supplier bottlenecks driving the -49.2% volume drop and mix-shift AOV loss.
3. **Focus Targeted Recovery on First-Time Buyers:** Audit checkout/delivery messaging for new shoppers instead of blanket discounting.
