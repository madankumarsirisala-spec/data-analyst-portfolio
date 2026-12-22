# E-commerce Sales KPI Dashboard

**Tech Stack:** SQL (CTEs, Joins, Window Functions `LAG`/`RANK`, Views) · Power BI (Star Schema, DAX) · Interactive HTML Companion

## Business Problem

Leadership and operations teams need a single view to monitor **order volume, net revenue, average order value (AOV), repeat-customer rate, and delivery delays** — without waiting for manual spreadsheet extracts or missing fulfilment bottlenecks.

This project models an e-commerce star schema (`Orders`, `Shipments`, `Customers`, `Products`), computes every KPI accurately in SQL and DAX, and presents the results through both:
1. A **Power BI Desktop kit** (`powerbi/dax_measures.dax` + `powerbi/powerbi_setup_guide.md` + ready-to-import star-schema CSVs)
2. A **live interactive HTML dashboard** (`dashboard/interactive_dashboard.html`) with Region, Category, and Channel slicers so anyone can explore the KPIs directly in a browser

> *Note on `.pbix`:* Power BI Desktop is a Windows-only binary application and cannot be generated natively on Linux. Every table, SQL view, DAX formula, and layout specification is included so the `.pbix` can be assembled in under 5 minutes.

## Headline KPIs (Oct 2025 – Sep 2026)

| KPI | Value |
|---|---:|
| Total Orders | **7,760** |
| Delivered Orders | **7,107** |
| Net Revenue | **₹1,84,00,262** (₹184.0L) |
| Gross Margin | **32.53%** |
| Average Order Value (AOV) | **₹2,589.03** |
| Repeat-Customer Rate | **86.39%** |
| Delivery Delay Rate | **18.61%** |
| Avg Late Days (Delayed Orders) | **2.98 days** |

### Top Exception Hotspot (Delivery Delays)

| Carrier | Region | Total Shipments | Delayed | Delay Rate | Avg Late Days |
|---|---|---:|---:|---:|---:|
| `Ecom Express` | East | 231 | 93 | **40.26%** | 3.10 d |
| `Shadowfax` | East | 184 | 64 | **34.78%** | 2.95 d |
| `Ecom Express` | North | 421 | 118 | **28.03%** | 3.13 d |
| `Ecom Express` | South | 553 | 154 | **27.85%** | 3.06 d |
| `Ecom Express` | West | 427 | 111 | **26.00%** | 2.94 d |

## Visual Previews

![E-commerce Sales KPI Dashboard Overview](dashboard/dashboard_overview.png)

![Carrier x Region Delivery Delay Exception Matrix](dashboard/delivery_exceptions.png)

## Project Structure

```text
03-ecommerce-sales-kpi-dashboard/
├── data/
│   ├── generate_data.py          # Reproducible star-schema dataset generator
│   ├── customers.csv             # 1,600 customers (Region, City, Segment)
│   ├── products.csv              # 40 SKUs across 5 categories
│   ├── orders.csv                # 7,760 orders (Oct 2025 – Sep 2026)
│   └── shipments.csv             # 7,484 shipments with carrier & delay tracking
├── sql/
│   ├── 01_kpi_queries.sql        # Headline, MoM, region/category, carrier & product KPIs
│   └── 02_powerbi_views.sql      # Reporting views for BI ingestion
├── powerbi/
│   ├── dax_measures.dax          # Copy-paste DAX measures matching SQL KPIs
│   └── powerbi_setup_guide.md    # Star-schema relationships & 2-page report blueprint
├── src/
│   └── build_dashboard.py        # SQLite verifier, CSV/PNG exporter & HTML dashboard builder
└── dashboard/
    ├── interactive_dashboard.html  # Self-contained cross-filtered dashboard
    ├── dashboard_overview.png      # Executive overview snapshot
    ├── delivery_exceptions.png     # Carrier × Region delay heatmap
    └── *.csv                       # SQL query result exports
```

## How to Run

```bash
# Regenerate sample datasets (optional)
python data/generate_data.py

# Run SQL KPI queries, generate charts & interactive dashboard
python src/build_dashboard.py
```

Open `dashboard/interactive_dashboard.html` in any browser to filter interactively by Region, Category, and Channel.
