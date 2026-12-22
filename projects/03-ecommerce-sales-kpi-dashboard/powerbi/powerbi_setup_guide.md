# Power BI Desktop Build Guide

This guide lets you recreate the interactive `.pbix` report in **Power BI Desktop** using the exact CSV datasets and DAX measures included in this repository.

> **Note:** Power BI Desktop `.pbix` files are proprietary Windows binaries and cannot be compiled natively in a Linux CI/dev environment. To ensure reviewers can inspect the live dashboard immediately from any browser, this project also ships a fully interactive, self-contained HTML dashboard (`dashboard/interactive_dashboard.html`) powered by the exact same SQL outputs.

## 1. Load Data (Star Schema)

Open **Power BI Desktop → Get Data → Text/CSV** and import:
- `data/orders.csv` (Fact table)
- `data/shipments.csv` (Fulfilment detail table)
- `data/customers.csv` (Dimension table)
- `data/products.csv` (Dimension table)

Create a Date dimension via **Modeling → New Table**:

```dax
DateTable =
ADDCOLUMNS (
    CALENDAR ( MIN ( Orders[order_date] ), MAX ( Orders[order_date] ) ),
    "Year", YEAR ( [Date] ),
    "Month", FORMAT ( [Date], "YYYY-MM" ),
    "Month Short", FORMAT ( [Date], "MMM YY" ),
    "Quarter", "Q" & QUARTER ( [Date] )
)
```

Mark `DateTable` as a **Date Table** on `[Date]`.

## 2. Configure Model Relationships

| From Table | Column | To Table | Column | Cardinality | Filter Direction |
|---|---|---|---|---|---|
| `Orders` | `customer_id` | `Customers` | `customer_id` | Many-to-One (`*:1`) | Single |
| `Orders` | `product_id` | `Products` | `product_id` | Many-to-One (`*:1`) | Single |
| `Orders` | `order_date` | `DateTable` | `Date` | Many-to-One (`*:1`) | Single |
| `Shipments` | `order_id` | `Orders` | `order_id` | Many-to-One / One-to-One | Single |

## 3. Add Measures

Create a blank table `_Measures` and copy the formulas from [`powerbi/dax_measures.dax`](dax_measures.dax). Format currency measures as `₹#,##0` and percentages as `0.0%`.

## 4. Recommended 2-Page Report Layout

### Page 1 — Executive Sales Overview
- **Top Slicers:** `DateTable[Month]`, `Customers[region]`, `Products[category]`, `Orders[sales_channel]`
- **KPI Cards Row:** `Total Orders`, `Net Revenue`, `AOV`, `Repeat Customer Rate %`, `Delivery Delay Rate %`
- **Line + Column Combo Chart:** Monthly `Net Revenue` (columns) and `AOV` (line)
- **Horizontal Bar Chart:** `Net Revenue` by `Products[category]`
- **Clustered Column Chart:** `Net Revenue` by `Customers[region]`

### Page 2 — Delivery & Exception Monitoring
- **Matrix Visual:** Rows = `Shipments[carrier]`, Columns = `Customers[region]`, Values = `Delivery Delay Rate %`
  - **Conditional Formatting:** Background color scale (`<15%` Green, `15%–22%` Amber, `>22%` Red)
- **Bar Chart:** `Avg Delay Days (Late Orders)` by `Shipments[carrier]`
- **Table Visual:** Top 10 Products by `Net Revenue`, `Gross Profit`, `Gross Margin %`
