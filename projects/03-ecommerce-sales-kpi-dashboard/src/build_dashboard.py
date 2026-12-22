"""Build E-commerce Sales KPI Dashboard outputs from SQLite & SQL queries.

Steps:
1. Load star-schema CSVs (customers, products, orders, shipments) into SQLite.
2. Create Power BI-ready views (sql/02_powerbi_views.sql).
3. Execute headline and breakdown SQL queries (sql/01_kpi_queries.sql).
4. Export CSV summary tables and static PNG charts for README preview.
5. Build a self-contained, zero-CDN interactive HTML dashboard mirroring the
   Power BI layout with live Region, Category, and Channel slicers.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
SQL_DIR = PROJECT_DIR / "sql"
DASH_DIR = PROJECT_DIR / "dashboard"
DB_PATH = DASH_DIR / "ecommerce.db"

PALETTE = {
    "navy": "#1B365D",
    "teal": "#0D9488",
    "blue": "#2563EB",
    "amber": "#D97706",
    "red": "#DC2626",
    "slate": "#64748B",
    "light": "#CBD5E1",
}


def load_star_schema(conn: sqlite3.Connection) -> None:
    for tbl in ["customers", "products", "orders", "shipments"]:
        df = pd.read_csv(DATA_DIR / f"{tbl}.csv")
        df.to_sql(tbl, conn, if_exists="replace", index=False)

    views_sql = (SQL_DIR / "02_powerbi_views.sql").read_text(encoding="utf-8")
    conn.executescript(views_sql)


def run_kpi_queries(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    raw_sql = (SQL_DIR / "01_kpi_queries.sql").read_text(encoding="utf-8")
    # Split SQL statements cleanly while preserving comments
    statements = [s.strip() for s in raw_sql.split(";") if s.strip() and "SELECT" in s.upper()]
    keys = ["headline", "monthly", "region_category", "carrier_region", "top_products"]
    results: dict[str, pd.DataFrame] = {}
    for k, stmt in zip(keys, statements):
        results[k] = pd.read_sql_query(stmt, conn)
    return results


def generate_static_charts(results: dict[str, pd.DataFrame]) -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": PALETTE["light"],
        "axes.linewidth": 0.8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })

    monthly = results["monthly"]
    reg_cat = results["region_category"]
    carrier_reg = results["carrier_region"]

    # Chart 1: 2x1 Dashboard Overview (Monthly Revenue + AOV, Revenue by Category & Region)
    fig = plt.figure(figsize=(11.5, 7.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], hspace=0.42, wspace=0.28)

    ax1 = fig.add_subplot(gs[0, :])
    x = np.arange(len(monthly))
    bars = ax1.bar(x, monthly["net_revenue"] / 1e5, color=PALETTE["navy"], width=0.62, label="Net Revenue (₹ Lakhs)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(monthly["year_month"], fontsize=9)
    ax1.set_ylabel("Net Revenue (₹ Lakhs)", fontsize=9.5, color=PALETTE["navy"])
    ax1.set_ylim(0, (monthly["net_revenue"].max() / 1e5) * 1.24)
    ax1.grid(axis="y", linestyle="--", alpha=0.35, color=PALETTE["light"])
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)

    ax1_r = ax1.twinx()
    ax1_r.plot(x, monthly["aov"], color=PALETTE["teal"], marker="o", linewidth=2.2, markersize=5.5, label="AOV (₹)")
    ax1_r.set_ylabel("Average Order Value (₹)", fontsize=9.5, color=PALETTE["teal"])
    ax1_r.set_ylim(monthly["aov"].min() * 0.82, monthly["aov"].max() * 1.15)
    ax1_r.spines["top"].set_visible(False)

    for b, v in zip(bars, monthly["net_revenue"] / 1e5):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.25, f"₹{v:.1f}L", ha="center", fontsize=7.8, color="#1E293B", fontweight="bold")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1_r.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True, facecolor="white", edgecolor=PALETTE["light"], fontsize=8.8, ncol=2)
    ax1.set_title("Monthly Net Revenue & Average Order Value (Oct 2025 – Sep 2026)", fontsize=12.8, fontweight="bold", color=PALETTE["navy"], loc="left", pad=12)

    # Bottom left: Revenue by Category
    ax2 = fig.add_subplot(gs[1, 0])
    cat_df = reg_cat.groupby("category", as_index=False)["net_revenue"].sum().sort_values("net_revenue")
    bars_c = ax2.barh(cat_df["category"], cat_df["net_revenue"] / 1e5, color=PALETTE["teal"], height=0.58)
    for b, v in zip(bars_c, cat_df["net_revenue"] / 1e5):
        ax2.text(b.get_width() + 0.8, b.get_y() + b.get_height() / 2, f"₹{v:.1f}L", va="center", fontsize=8.8, fontweight="bold", color="#1E293B")
    ax2.set_xlim(0, (cat_df["net_revenue"].max() / 1e5) * 1.24)
    ax2.set_xlabel("Net Revenue (₹ Lakhs)", fontsize=9, color=PALETTE["slate"])
    ax2.set_title("Net Revenue by Category", fontsize=11.5, fontweight="bold", color=PALETTE["navy"], loc="left", pad=8)
    ax2.grid(axis="x", linestyle="--", alpha=0.35, color=PALETTE["light"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    # Bottom right: Revenue by Region
    ax3 = fig.add_subplot(gs[1, 1])
    reg_df = reg_cat.groupby("region", as_index=False)["net_revenue"].sum().sort_values("net_revenue", ascending=False)
    bars_r = ax3.bar(reg_df["region"], reg_df["net_revenue"] / 1e5, color=PALETTE["blue"], width=0.55)
    for b, v in zip(bars_r, reg_df["net_revenue"] / 1e5):
        ax3.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"₹{v:.1f}L", ha="center", fontsize=8.8, fontweight="bold", color="#1E293B")
    ax3.set_ylim(0, (reg_df["net_revenue"].max() / 1e5) * 1.22)
    ax3.set_ylabel("Net Revenue (₹ Lakhs)", fontsize=9, color=PALETTE["slate"])
    ax3.set_title("Net Revenue by Region", fontsize=11.5, fontweight="bold", color=PALETTE["navy"], loc="left", pad=8)
    ax3.grid(axis="y", linestyle="--", alpha=0.35, color=PALETTE["light"])
    ax3.spines["top"].set_visible(False)
    ax3.spines["right"].set_visible(False)

    fig.savefig(DASH_DIR / "dashboard_overview.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Carrier × Region Delivery Delay Heatmap
    pivot = carrier_reg.pivot(index="carrier", columns="region", values="delay_rate_pct").fillna(0)
    pivot = pivot[["East", "North", "South", "West"]]
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    im = ax.imshow(pivot.values, cmap="YlOrRd", vmin=5, vmax=38, aspect="auto")
    ax.set_xticks(np.arange(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns, fontsize=10, fontweight="bold", color=PALETTE["navy"])
    ax.set_yticks(np.arange(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=10, color=PALETTE["navy"])
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            val = pivot.values[i, j]
            ax.text(j, i, f"{val:.1f}%", ha="center", va="center", fontsize=10, fontweight="bold", color="white" if val > 25 else "#1E293B")
    cbar = fig.colorbar(im, ax=ax, shrink=0.9)
    cbar.set_label("Late Delivery Rate (%)", fontsize=9, color=PALETTE["slate"])
    ax.set_title("Delivery Delay Rate (%) by Carrier & Region — Exception Matrix", fontsize=12, fontweight="bold", color=PALETTE["navy"], loc="left", pad=12)
    fig.tight_layout()
    fig.savefig(DASH_DIR / "delivery_exceptions.png", dpi=160)
    plt.close(fig)


def build_interactive_html(conn: sqlite3.Connection, results: dict[str, pd.DataFrame]) -> None:
    # Compact fact rows for true live cross-filtering in browser (zero external CDN needed)
    fact_df = pd.read_sql_query(
        """
        SELECT
            SUBSTR(order_date, 1, 7) AS ym,
            customer_id AS cid,
            region AS r,
            category AS cat,
            sales_channel AS ch,
            order_status AS st,
            ROUND(net_revenue, 2) AS rev,
            ROUND(net_revenue - cogs, 2) AS prof,
            COALESCE(carrier, '') AS car,
            COALESCE(delivery_status, '') AS ds,
            COALESCE(delay_days, 0) AS dd
        FROM vw_sales_enriched
        """,
        conn,
    )
    # Encode as compact arrays to keep file small and fast
    months = sorted(fact_df["ym"].unique().tolist())
    regions = sorted(fact_df["r"].unique().tolist())
    categories = sorted(fact_df["cat"].unique().tolist())
    channels = sorted(fact_df["ch"].unique().tolist())
    carriers = sorted([c for c in fact_df["car"].unique().tolist() if c])

    cust_map = {c: i for i, c in enumerate(fact_df["cid"].unique())}
    m_map = {v: i for i, v in enumerate(months)}
    r_map = {v: i for i, v in enumerate(regions)}
    cat_map = {v: i for i, v in enumerate(categories)}
    ch_map = {v: i for i, v in enumerate(channels)}
    car_map = {v: i for i, v in enumerate(carriers)}
    st_map = {"Delivered": 0, "Returned": 1, "Cancelled": 2}
    ds_map = {"": 0, "On-Time": 1, "Delayed": 2}

    compact_rows = [
        [
            m_map[row.ym],
            cust_map[row.cid],
            r_map[row.r],
            cat_map[row.cat],
            ch_map[row.ch],
            st_map[row.st],
            round(float(row.rev), 2),
            round(float(row.prof), 2),
            car_map[row.car] if row.car else -1,
            ds_map[row.ds],
            int(row.dd),
        ]
        for row in fact_df.itertuples(index=False)
    ]

    top_products = results["top_products"].to_dict(orient="records")

    payload = {
        "months": months,
        "regions": regions,
        "categories": categories,
        "channels": channels,
        "carriers": carriers,
        "rows": compact_rows,
        "topProducts": top_products,
    }
    payload_json = json.dumps(payload, separators=(",", ":"))

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>E-commerce Sales KPI Dashboard — Madan Kumar Sale</title>
<style>
  :root {{
    --navy:#1B365D; --navy-soft:#264B7F; --teal:#0D9488; --blue:#2563EB;
    --amber:#D97706; --red:#DC2626; --bg:#F4F6F9; --card:#FFFFFF;
    --text:#1E293B; --muted:#64748B; --border:#E2E8F0;
  }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.45; }}
  .topbar {{ background:var(--navy); color:#fff; padding:18px 28px; display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:14px; }}
  .topbar h1 {{ font-size:20px; font-weight:700; letter-spacing:-0.015em; }}
  .topbar p {{ font-size:12.5px; color:#CBD5E1; margin-top:2px; }}
  .slicers {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; }}
  .slicer {{ display:flex; flex-direction:column; gap:3px; }}
  .slicer label {{ font-size:10.5px; text-transform:uppercase; letter-spacing:0.06em; color:#CBD5E1; }}
  .slicer select {{ background:#fff; color:var(--text); border:none; border-radius:6px; padding:6px 10px; font-size:12.5px; font-weight:500; min-width:130px; cursor:pointer; }}
  .reset-btn {{ background:rgba(255,255,255,0.14); color:#fff; border:1px solid rgba(255,255,255,0.28); border-radius:6px; padding:7px 12px; font-size:12px; cursor:pointer; align-self:flex-end; }}
  .reset-btn:hover {{ background:rgba(255,255,255,0.24); }}
  main {{ max-width:1280px; margin:0 auto; padding:22px 24px 36px; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:14px; margin-bottom:20px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:16px 18px; box-shadow:0 1px 2px rgba(15,23,42,0.04); }}
  .kpi .lbl {{ font-size:11.5px; text-transform:uppercase; letter-spacing:0.05em; color:var(--muted); margin-bottom:6px; }}
  .kpi .val {{ font-size:24px; font-weight:700; color:var(--navy); font-variant-numeric:tabular-nums; }}
  .kpi .sub {{ font-size:11.5px; color:var(--muted); margin-top:4px; }}
  .kpi .val.good {{ color:var(--teal); }}
  .kpi .val.bad {{ color:var(--red); }}
  .row-2 {{ display:grid; grid-template-columns:1.6fr 1fr; gap:16px; margin-bottom:16px; }}
  .row-even {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-bottom:16px; }}
  @media (max-width:920px) {{ .row-2, .row-even {{ grid-template-columns:1fr; }} }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:18px 20px; box-shadow:0 1px 2px rgba(15,23,42,0.04); overflow-x:auto; }}
  .card h2 {{ font-size:14.5px; color:var(--navy); margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; }}
  .card h2 span {{ font-size:11.5px; font-weight:400; color:var(--muted); }}
  svg {{ width:100%; height:auto; display:block; }}
  table {{ width:100%; border-collapse:collapse; font-size:12.8px; }}
  th, td {{ padding:8px 10px; border-bottom:1px solid var(--border); text-align:left; }}
  th {{ font-size:11px; text-transform:uppercase; letter-spacing:0.04em; color:var(--muted); background:#F8FAFC; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:99px; font-size:11px; font-weight:600; }}
  .pill-ok {{ background:#CCFBF1; color:#115E59; }}
  .pill-warn {{ background:#FEF3C7; color:#92400E; }}
  .pill-crit {{ background:#FEE2E2; color:#991B1B; }}
  .bar-row {{ display:grid; grid-template-columns:118px 1fr 78px; align-items:center; gap:10px; margin-bottom:10px; font-size:12.5px; }}
  .bar-track {{ background:#F1F5F9; border-radius:5px; height:20px; overflow:hidden; }}
  .bar-fill {{ height:100%; border-radius:5px; transition:width 0.25s ease; }}
  footer {{ text-align:center; font-size:12px; color:var(--muted); margin-top:12px; }}
</style>
</head>
<body>
<header class="topbar">
  <div>
    <h1>E-commerce Sales &amp; Delivery KPI Dashboard</h1>
    <p>Interactive SQL + Power BI Companion &middot; Oct 2025 – Sep 2026 &middot; Madan Kumar Sale</p>
  </div>
  <div class="slicers">
    <div class="slicer"><label for="fRegion">Region</label><select id="fRegion"><option value="ALL">All Regions</option></select></div>
    <div class="slicer"><label for="fCat">Category</label><select id="fCat"><option value="ALL">All Categories</option></select></div>
    <div class="slicer"><label for="fChan">Channel</label><select id="fChan"><option value="ALL">All Channels</option></select></div>
    <button class="reset-btn" id="btnReset" type="button">Reset Filters</button>
  </div>
</header>
<main>
  <section class="kpi-grid">
    <div class="kpi"><div class="lbl">Order Volume</div><div class="val" id="kOrders">—</div><div class="sub" id="kDelivered">— delivered</div></div>
    <div class="kpi"><div class="lbl">Net Revenue</div><div class="val" id="kRev">—</div><div class="sub" id="kMargin">Margin: —</div></div>
    <div class="kpi"><div class="lbl">Average Order Value</div><div class="val" id="kAov">—</div><div class="sub">Delivered orders</div></div>
    <div class="kpi"><div class="lbl">Repeat-Customer Rate</div><div class="val good" id="kRepeat">—</div><div class="sub" id="kCust">— active buyers</div></div>
    <div class="kpi"><div class="lbl">Delivery Delay Rate</div><div class="val bad" id="kDelay">—</div><div class="sub" id="kDelayDays">Avg late: — days</div></div>
  </section>

  <section class="row-2">
    <div class="card">
      <h2>Monthly Net Revenue Trend <span>Delivered orders (₹ Lakhs)</span></h2>
      <div id="chartMonthly"></div>
    </div>
    <div class="card">
      <h2>Revenue by Category <span>Share of net revenue</span></h2>
      <div id="chartCat"></div>
    </div>
  </section>

  <section class="row-even">
    <div class="card">
      <h2>Carrier Delivery Exceptions <span>Conditional thresholds: &gt;22% Critical</span></h2>
      <table>
        <thead><tr><th>Carrier</th><th class="num">Shipments</th><th class="num">Delayed</th><th class="num">Delay Rate</th><th class="num">Avg Late</th><th>Status</th></tr></thead>
        <tbody id="tblCarrier"></tbody>
      </table>
    </div>
    <div class="card">
      <h2>Regional Summary <span>Live cross-filtered metrics</span></h2>
      <table>
        <thead><tr><th>Region</th><th class="num">Orders</th><th class="num">Net Revenue</th><th class="num">AOV</th><th class="num">Delay %</th></tr></thead>
        <tbody id="tblRegion"></tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <h2>Top 10 Products by Net Revenue <span>Overall dataset benchmark (SQL verified)</span></h2>
    <table>
      <thead><tr><th>Product</th><th>Category</th><th class="num">Units Sold</th><th class="num">Net Revenue</th><th class="num">Gross Profit</th><th class="num">Margin %</th></tr></thead>
      <tbody id="tblProducts"></tbody>
    </table>
  </section>

  <footer>Built from SQLite star-schema views (<code>sql/01_kpi_queries.sql</code>) &middot; DAX formulas available in <code>powerbi/dax_measures.dax</code></footer>
</main>
<script>
const DATA = {payload_json};

const fmtINR = n => '₹' + Math.round(n).toLocaleString('en-IN');
const fmtLakhs = n => '₹' + (n / 1e5).toFixed(2) + 'L';

function populateSelect(id, items) {{
  const el = document.getElementById(id);
  items.forEach((v, idx) => {{
    const opt = document.createElement('option');
    opt.value = String(idx);
    opt.textContent = v;
    el.appendChild(opt);
  }});
}}

populateSelect('fRegion', DATA.regions);
populateSelect('fCat', DATA.categories);
populateSelect('fChan', DATA.channels);

// Static Top 10 Products table
document.getElementById('tblProducts').innerHTML = DATA.topProducts.map(p => `
  <tr>
    <td><strong>${{p.product_name}}</strong></td>
    <td>${{p.category}}</td>
    <td class="num">${{Number(p.units_sold).toLocaleString('en-IN')}}</td>
    <td class="num">${{fmtINR(p.net_revenue)}}</td>
    <td class="num">${{fmtINR(p.gross_profit)}}</td>
    <td class="num">${{Number(p.margin_pct).toFixed(1)}}%</td>
  </tr>`).join('');

function render() {{
  const rVal = document.getElementById('fRegion').value;
  const cVal = document.getElementById('fCat').value;
  const chVal = document.getElementById('fChan').value;

  const filtered = DATA.rows.filter(row =>
    (rVal === 'ALL' || row[2] === Number(rVal)) &&
    (cVal === 'ALL' || row[3] === Number(cVal)) &&
    (chVal === 'ALL' || row[4] === Number(chVal))
  );

  let totalOrders = filtered.length;
  let delivered = 0, netRev = 0, grossProf = 0;
  let shipments = 0, delayed = 0, lateDaysSum = 0;
  const custOrders = new Map();
  const byMonth = DATA.months.map(() => 0);
  const byCat = DATA.categories.map(() => 0);
  const byCarrier = DATA.carriers.map(() => ({{ ship: 0, del: 0, dd: 0 }}));
  const byReg = DATA.regions.map(() => ({{ ord: 0, deliv: 0, rev: 0, ship: 0, delay: 0 }}));

  for (const row of filtered) {{
    const [m, cid, r, cat, ch, st, rev, prof, car, ds, dd] = row;
    byReg[r].ord += 1;
    if (st === 0) {{
      delivered += 1;
      netRev += rev;
      grossProf += prof;
      byMonth[m] += rev;
      byCat[cat] += rev;
      byReg[r].deliv += 1;
      byReg[r].rev += rev;
      custOrders.set(cid, (custOrders.get(cid) || 0) + 1);
    }}
    if (car >= 0 && ds > 0) {{
      shipments += 1;
      byCarrier[car].ship += 1;
      byReg[r].ship += 1;
      if (ds === 2) {{
        delayed += 1;
        lateDaysSum += dd;
        byCarrier[car].del += 1;
        byCarrier[car].dd += dd;
        byReg[r].delay += 1;
      }}
    }}
  }}

  const activeCust = custOrders.size;
  let repeatCust = 0;
  custOrders.forEach(cnt => {{ if (cnt >= 2) repeatCust += 1; }});

  const aov = delivered ? netRev / delivered : 0;
  const margin = netRev ? (grossProf / netRev) * 100 : 0;
  const repRate = activeCust ? (repeatCust / activeCust) * 100 : 0;
  const delayRate = shipments ? (delayed / shipments) * 100 : 0;
  const avgLate = delayed ? lateDaysSum / delayed : 0;

  document.getElementById('kOrders').textContent = totalOrders.toLocaleString('en-IN');
  document.getElementById('kDelivered').textContent = `${{delivered.toLocaleString('en-IN')}} delivered`;
  document.getElementById('kRev').textContent = fmtLakhs(netRev);
  document.getElementById('kMargin').textContent = `Gross margin: ${{margin.toFixed(1)}}%`;
  document.getElementById('kAov').textContent = fmtINR(aov);
  document.getElementById('kRepeat').textContent = `${{repRate.toFixed(1)}}%`;
  document.getElementById('kCust').textContent = `${{repeatCust.toLocaleString('en-IN')}} of ${{activeCust.toLocaleString('en-IN')}} buyers`;
  document.getElementById('kDelay').textContent = `${{delayRate.toFixed(1)}}%`;
  document.getElementById('kDelayDays').textContent = `Avg late: ${{avgLate.toFixed(2)}} days`;

  // SVG Monthly Bar Chart
  const maxM = Math.max(...byMonth, 1);
  const W = 720, H = 235, padL = 44, padR = 14, padT = 22, padB = 34;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const bw = plotW / byMonth.length * 0.62;
  let bars = '';
  for (let i = 0; i < byMonth.length; i++) {{
    const x = padL + (i + 0.5) * (plotW / byMonth.length) - bw / 2;
    const h = (byMonth[i] / maxM) * plotH;
    const y = padT + plotH - h;
    const lbl = DATA.months[i].slice(2);
    bars += `<rect x="${{x.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{bw.toFixed(1)}}" height="${{Math.max(h, 0).toFixed(1)}}" rx="4" fill="#1B365D"></rect>`;
    bars += `<text x="${{(x + bw/2).toFixed(1)}}" y="${{(y - 5).toFixed(1)}}" text-anchor="middle" font-size="9.5" font-weight="600" fill="#1E293B">${{(byMonth[i]/1e5).toFixed(1)}}</text>`;
    bars += `<text x="${{(x + bw/2).toFixed(1)}}" y="${{H - 12}}" text-anchor="middle" font-size="9.5" fill="#64748B">${{lbl}}</text>`;
  }}
  document.getElementById('chartMonthly').innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}">
    <line x1="${{padL}}" y1="${{padT+plotH}}" x2="${{W-padR}}" y2="${{padT+plotH}}" stroke="#CBD5E1"/>
    ${{bars}}
  </svg>`;

  // Horizontal Category Bars
  const catSorted = DATA.categories.map((name, i) => ({{ name, val: byCat[i] }})).sort((a, b) => b.val - a.val);
  const maxC = Math.max(...catSorted.map(d => d.val), 1);
  const colors = ['#0D9488', '#1B365D', '#2563EB', '#475569', '#94A3B8'];
  document.getElementById('chartCat').innerHTML = catSorted.map((d, idx) => `
    <div class="bar-row">
      <span>${{d.name}}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${{(d.val/maxC*100).toFixed(1)}}%;background:${{colors[idx % colors.length]}}"></div></div>
      <span class="num"><strong>${{fmtLakhs(d.val)}}</strong></span>
    </div>`).join('');

  // Carrier Table
  const carRows = DATA.carriers.map((name, i) => {{
    const s = byCarrier[i];
    const pct = s.ship ? (s.del / s.ship) * 100 : 0;
    const avg = s.del ? s.dd / s.del : 0;
    return {{ name, ship: s.ship, del: s.del, pct, avg }};
  }}).sort((a, b) => b.pct - a.pct);

  document.getElementById('tblCarrier').innerHTML = carRows.map(c => {{
    const cls = c.pct >= 22 ? 'pill-crit' : (c.pct >= 15 ? 'pill-warn' : 'pill-ok');
    const lbl = c.pct >= 22 ? 'Critical' : (c.pct >= 15 ? 'Watch' : 'Healthy');
    return `<tr>
      <td><strong>${{c.name}}</strong></td>
      <td class="num">${{c.ship.toLocaleString('en-IN')}}</td>
      <td class="num">${{c.del.toLocaleString('en-IN')}}</td>
      <td class="num">${{c.pct.toFixed(1)}}%</td>
      <td class="num">${{c.avg.toFixed(2)}}d</td>
      <td><span class="pill ${{cls}}">${{lbl}}</span></td>
    </tr>`;
  }}).join('');

  // Region Table
  document.getElementById('tblRegion').innerHTML = DATA.regions.map((name, i) => {{
    const g = byReg[i];
    const rAov = g.deliv ? g.rev / g.deliv : 0;
    const rDelay = g.ship ? (g.delay / g.ship) * 100 : 0;
    return `<tr>
      <td><strong>${{name}}</strong></td>
      <td class="num">${{g.ord.toLocaleString('en-IN')}}</td>
      <td class="num">${{fmtLakhs(g.rev)}}</td>
      <td class="num">${{fmtINR(rAov)}}</td>
      <td class="num">${{rDelay.toFixed(1)}}%</td>
    </tr>`;
  }}).join('');
}}

['fRegion', 'fCat', 'fChan'].forEach(id => document.getElementById(id).addEventListener('change', render));
document.getElementById('btnReset').addEventListener('click', () => {{
  ['fRegion', 'fCat', 'fChan'].forEach(id => document.getElementById(id).value = 'ALL');
  render();
}});
render();
</script>
</body>
</html>"""
    (DASH_DIR / "interactive_dashboard.html").write_text(html_doc, encoding="utf-8")


def main() -> None:
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        load_star_schema(conn)
        results = run_kpi_queries(conn)
        for name, df in results.items():
            df.to_csv(DASH_DIR / f"{name}.csv", index=False)
        generate_static_charts(results)
        build_interactive_html(conn, results)

    print("=== E-commerce KPI Dashboard Built ===")
    print(results["headline"].to_string(index=False))
    print("\nWorst Carrier × Region Delay Rates:")
    print(results["carrier_region"].head(5).to_string(index=False))


if __name__ == "__main__":
    main()
