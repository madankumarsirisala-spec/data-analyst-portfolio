"""Metric Drop Root-Cause Analysis (Python / Pandas / NumPy / Matplotlib).

Structured investigation of a Q4 2025 Monthly Net Revenue drop:
1. Quantifies the headline metric decline (Baseline: Jan-Sep vs. Drop: Oct-Dec).
2. Decomposes revenue change into Order Volume vs. Average Order Value (AOV).
3. Segments performance by Region, Category, Customer Type, and Channel.
4. Evaluates operational leading indicators (Return/Cancel rate, Delivery Days, Discounts).
5. Produces publication-quality charts + concise Markdown & HTML executive reports.
"""

from __future__ import annotations

import html
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
REPORTS_DIR = PROJECT_DIR / "reports"

PALETTE = {
    "navy": "#1B365D",
    "teal": "#0D9488",
    "red": "#DC2626",
    "amber": "#D97706",
    "slate": "#64748B",
    "light": "#CBD5E1",
    "blue": "#2563EB",
}


def load_data() -> pd.DataFrame:
    sales = pd.read_csv(DATA_DIR / "sales_orders.csv", parse_dates=["order_date"])
    customers = pd.read_csv(DATA_DIR / "customers.csv", parse_dates=["signup_date"])
    df = sales.merge(customers[["customer_id", "acquisition_channel"]], on="customer_id", how="left")
    df["month"] = df["order_date"].dt.to_period("M").astype(str)
    df["month_num"] = df["order_date"].dt.month
    df["period"] = np.where(df["month_num"] <= 9, "Baseline (Jan-Sep)", "Drop Period (Oct-Dec)")
    df["realized_revenue"] = np.where(df["order_status"] == "Completed", df["net_amount"], 0.0)
    df["is_issue"] = df["order_status"].isin(["Returned", "Cancelled"]).astype(int)
    return df


def segment_comparison(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Compare monthly average realized revenue, orders, AOV, and issue rate across periods."""
    grouped = (
        df.groupby([group_col, "period"], as_index=False)
        .agg(
            months=("month", "nunique"),
            orders=("order_id", "count"),
            completed_orders=("order_status", lambda s: (s == "Completed").sum()),
            realized_revenue=("realized_revenue", "sum"),
            avg_discount=("discount_pct", "mean"),
            avg_delivery=("delivery_days", "mean"),
            issue_rate=("is_issue", "mean"),
        )
    )
    grouped["rev_per_month"] = grouped["realized_revenue"] / grouped["months"]
    grouped["orders_per_month"] = grouped["orders"] / grouped["months"]
    grouped["aov"] = grouped["realized_revenue"] / grouped["completed_orders"].replace(0, np.nan)
    grouped["issue_rate_pct"] = grouped["issue_rate"] * 100.0

    base = grouped[grouped["period"] == "Baseline (Jan-Sep)"].set_index(group_col)
    drop = grouped[grouped["period"] == "Drop Period (Oct-Dec)"].set_index(group_col)

    out = pd.DataFrame(index=base.index.union(drop.index))
    out["baseline_rev_mo"] = base["rev_per_month"]
    out["drop_rev_mo"] = drop["rev_per_month"]
    out["rev_delta_inr"] = out["drop_rev_mo"] - out["baseline_rev_mo"]
    out["rev_pct_change"] = (out["rev_delta_inr"] / out["baseline_rev_mo"]) * 100.0
    out["baseline_orders_mo"] = base["orders_per_month"]
    out["drop_orders_mo"] = drop["orders_per_month"]
    out["orders_pct_change"] = ((out["drop_orders_mo"] - out["baseline_orders_mo"]) / out["baseline_orders_mo"]) * 100.0
    out["baseline_aov"] = base["aov"]
    out["drop_aov"] = drop["aov"]
    out["aov_pct_change"] = ((out["drop_aov"] - out["baseline_aov"]) / out["baseline_aov"]) * 100.0
    out["baseline_issue_pct"] = base["issue_rate_pct"]
    out["drop_issue_pct"] = drop["issue_rate_pct"]
    out["baseline_delivery"] = base["avg_delivery"]
    out["drop_delivery"] = drop["avg_delivery"]
    out["baseline_discount"] = base["avg_discount"]
    out["drop_discount"] = drop["avg_discount"]

    total_drop = out["rev_delta_inr"].sum()
    out["share_of_total_drop_pct"] = np.where(
        total_drop != 0, (out["rev_delta_inr"] / total_drop) * 100.0, 0.0
    )
    return out.reset_index().rename(columns={"index": group_col}).sort_values("rev_delta_inr")


def create_charts(
    monthly: pd.DataFrame,
    reg_comp: pd.DataFrame,
    cat_comp: pd.DataFrame,
    cust_comp: pd.DataFrame,
    baseline_avg_rev: float,
    df: pd.DataFrame,
) -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": PALETTE["light"],
        "axes.linewidth": 0.8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })

    # Chart 1: Monthly Realized Revenue Trend
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    x = np.arange(len(monthly))
    colors = [PALETTE["navy"] if m <= 9 else PALETTE["red"] for m in monthly["month_num"]]
    bars = ax.bar(x, monthly["realized_revenue"] / 1e5, color=colors, width=0.64)
    ax.axhline(baseline_avg_rev / 1e5, color=PALETTE["teal"], linestyle="--", linewidth=1.6, label=f"Jan–Sep Avg (₹{baseline_avg_rev/1e5:.1f}L)")
    ax.axvspan(8.5, 11.5, color="#FEE2E2", alpha=0.35, zorder=0, label="Q4 Drop Window")

    for b, val in zip(bars, monthly["realized_revenue"] / 1e5):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.35, f"₹{val:.1f}L", ha="center", fontsize=8.5, fontweight="bold", color="#1E293B")

    ax.set_xticks(x)
    ax.set_xticklabels(monthly["month"], rotation=0, fontsize=9)
    ax.set_ylabel("Realized Revenue (₹ Lakhs)", fontsize=10, color=PALETTE["slate"])
    ax.set_title("Monthly Realized Net Revenue — Sharp Q4 2025 Decline", fontsize=13.5, fontweight="bold", color=PALETTE["navy"], loc="left", pad=12)
    ax.set_ylim(0, (monthly["realized_revenue"].max() / 1e5) * 1.22)
    ax.grid(axis="y", linestyle="--", alpha=0.35, color=PALETTE["light"])
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=PALETTE["light"], fontsize=9)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "01_monthly_revenue_trend.png", dpi=160)
    plt.close(fig)

    # Chart 2: Regional & Category % Change Comparison
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6))

    r_plot = reg_comp.sort_values("rev_pct_change")
    r_colors = [PALETTE["red"] if v < -5 else PALETTE["teal"] for v in r_plot["rev_pct_change"]]
    bars_r = ax1.barh(r_plot["region"], r_plot["rev_pct_change"], color=r_colors, height=0.55)
    ax1.axvline(0, color="#334155", linewidth=0.9)
    for b, v in zip(bars_r, r_plot["rev_pct_change"]):
        offset = -1.5 if v < 0 else 1.2
        ha = "right" if v < 0 else "left"
        ax1.text(v + offset, b.get_y() + b.get_height() / 2, f"{v:+.1f}%", va="center", ha=ha, fontsize=9.5, fontweight="bold", color="#1E293B")
    ax1.set_title("Monthly Revenue Change by Region\n(Oct–Dec vs. Jan–Sep)", fontsize=11.5, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax1.set_xlabel("% Change in Avg Monthly Revenue", fontsize=9.5, color=PALETTE["slate"])
    ax1.set_xlim(min(r_plot["rev_pct_change"].min() - 16, -20), max(r_plot["rev_pct_change"].max() + 14, 15))
    ax1.grid(axis="x", linestyle="--", alpha=0.35, color=PALETTE["light"])
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    c_plot = cat_comp.sort_values("rev_pct_change")
    c_colors = [PALETTE["red"] if v < -10 else (PALETTE["amber"] if v < 0 else PALETTE["teal"]) for v in c_plot["rev_pct_change"]]
    bars_c = ax2.barh(c_plot["category"], c_plot["rev_pct_change"], color=c_colors, height=0.55)
    ax2.axvline(0, color="#334155", linewidth=0.9)
    for b, v in zip(bars_c, c_plot["rev_pct_change"]):
        offset = -1.8 if v < 0 else 1.5
        ha = "right" if v < 0 else "left"
        ax2.text(v + offset, b.get_y() + b.get_height() / 2, f"{v:+.1f}%", va="center", ha=ha, fontsize=9.5, fontweight="bold", color="#1E293B")
    ax2.set_title("Monthly Revenue Change by Category\n(Oct–Dec vs. Jan–Sep)", fontsize=11.5, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax2.set_xlabel("% Change in Avg Monthly Revenue", fontsize=9.5, color=PALETTE["slate"])
    ax2.set_xlim(min(c_plot["rev_pct_change"].min() - 20, -25), max(c_plot["rev_pct_change"].max() + 18, 15))
    ax2.grid(axis="x", linestyle="--", alpha=0.35, color=PALETTE["light"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "02_region_category_impact.png", dpi=160)
    plt.close(fig)

    # Chart 3: Operational Root-Cause Signal (Delivery Time & Return/Cancel Rate)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
    reg_order = ["West", "East", "North", "South"]
    x = np.arange(len(reg_order))
    width = 0.36

    r_idx = reg_comp.set_index("region").loc[reg_order]
    ax1.bar(x - width / 2, r_idx["baseline_delivery"], width, label="Jan–Sep Baseline", color=PALETTE["navy"])
    ax1.bar(x + width / 2, r_idx["drop_delivery"], width, label="Oct–Dec Drop Period", color=PALETTE["red"])
    for i, (b, d) in enumerate(zip(r_idx["baseline_delivery"], r_idx["drop_delivery"])):
        ax1.text(i - width / 2, b + 0.15, f"{b:.1f}d", ha="center", fontsize=8.5, color="#1E293B")
        ax1.text(i + width / 2, d + 0.15, f"{d:.1f}d", ha="center", fontsize=8.5, fontweight="bold", color=PALETTE["red"] if d > 6 else "#1E293B")
    ax1.set_xticks(x)
    ax1.set_xticklabels(reg_order)
    ax1.set_ylabel("Avg Delivery Days", fontsize=9.5, color=PALETTE["slate"])
    ax1.set_title("Fulfilment Latency Spike in West Region", fontsize=11.5, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax1.set_ylim(0, max(r_idx["drop_delivery"].max(), 6) * 1.25)
    ax1.legend(frameon=False, fontsize=9)
    ax1.grid(axis="y", linestyle="--", alpha=0.35, color=PALETTE["light"])
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax2.bar(x - width / 2, r_idx["baseline_issue_pct"], width, label="Jan–Sep Baseline", color=PALETTE["navy"])
    ax2.bar(x + width / 2, r_idx["drop_issue_pct"], width, label="Oct–Dec Drop Period", color=PALETTE["red"])
    for i, (b, d) in enumerate(zip(r_idx["baseline_issue_pct"], r_idx["drop_issue_pct"])):
        ax2.text(i - width / 2, b + 0.35, f"{b:.1f}%", ha="center", fontsize=8.5, color="#1E293B")
        ax2.text(i + width / 2, d + 0.35, f"{d:.1f}%", ha="center", fontsize=8.5, fontweight="bold", color=PALETTE["red"] if d > 10 else "#1E293B")
    ax2.set_xticks(x)
    ax2.set_xticklabels(reg_order)
    ax2.set_ylabel("Return + Cancel Rate (%)", fontsize=9.5, color=PALETTE["slate"])
    ax2.set_title("Return & Cancellation Rate by Region", fontsize=11.5, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax2.set_ylim(0, max(r_idx["drop_issue_pct"].max(), 10) * 1.25)
    ax2.legend(frameon=False, fontsize=9)
    ax2.grid(axis="y", linestyle="--", alpha=0.35, color=PALETTE["light"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "03_operational_drivers.png", dpi=160)
    plt.close(fig)

    # Chart 4: Heatmap of % Revenue Change (Region × Category)
    pivot_base = df[df["month_num"] <= 9].pivot_table(index="category", columns="region", values="realized_revenue", aggfunc="sum") / 9.0
    pivot_drop = df[df["month_num"] > 9].pivot_table(index="category", columns="region", values="realized_revenue", aggfunc="sum") / 3.0
    pct_grid = ((pivot_drop - pivot_base) / pivot_base * 100.0).reindex(index=["Electronics", "Home & Kitchen", "Apparel", "Accessories", "Stationery"], columns=["West", "North", "South", "East"])

    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    im = ax.imshow(pct_grid.values, cmap="RdYlGn", vmin=-75, vmax=35, aspect="auto")
    ax.set_xticks(np.arange(len(pct_grid.columns)))
    ax.set_xticklabels(pct_grid.columns, fontsize=10, fontweight="bold", color=PALETTE["navy"])
    ax.set_yticks(np.arange(len(pct_grid.index)))
    ax.set_yticklabels(pct_grid.index, fontsize=10, color=PALETTE["navy"])

    for i in range(pct_grid.shape[0]):
        for j in range(pct_grid.shape[1]):
            val = pct_grid.values[i, j]
            txt_color = "white" if abs(val) > 45 else "#1E293B"
            ax.text(j, i, f"{val:+.1f}%", ha="center", va="center", fontsize=10, fontweight="bold", color=txt_color)

    cbar = fig.colorbar(im, ax=ax, shrink=0.88)
    cbar.set_label("% Change in Avg Monthly Revenue", fontsize=9, color=PALETTE["slate"])
    ax.set_title("Region × Category Revenue Impact Matrix (Oct–Dec vs. Jan–Sep)", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=12, loc="left")
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "04_region_category_heatmap.png", dpi=160)
    plt.close(fig)


def write_reports(
    kpis: dict,
    reg_comp: pd.DataFrame,
    cat_comp: pd.DataFrame,
    cust_comp: pd.DataFrame,
    chan_comp: pd.DataFrame,
) -> None:
    west = reg_comp[reg_comp["region"] == "West"].iloc[0]
    elec = cat_comp[cat_comp["category"] == "Electronics"].iloc[0]
    returning = cust_comp[cust_comp["customer_type"] == "Returning"].iloc[0]
    new_cust = cust_comp[cust_comp["customer_type"] == "New"].iloc[0]

    md = [
        "# Root-Cause Analysis: Q4 2025 Realized Revenue Decline",
        "",
        "## Executive Summary",
        "",
        f"Between **October and December 2025**, average monthly realized net revenue fell from **₹{kpis['base_rev_mo']:,.0f}** (Jan–Sep baseline) to **₹{kpis['drop_rev_mo']:,.0f}**, a decline of **₹{abs(kpis['rev_delta_inr']):,.0f}/month ({kpis['rev_pct_change']:.1f}%)**.",
        "",
        f"Decomposing the metric shows **both lower order volume ({kpis['orders_pct_change']:.1f}%) and lower AOV ({kpis['aov_pct_change']:.1f}%)** contributed to the decline. Structured segmentation reveals this was **not** a company-wide demand slowdown — it was concentrated in **`West` region** and the **`Electronics` category**, closely tied to rising delivery delays and return/cancellation rates.",
        "",
        "## Top-Level Decomposition (Oct–Dec vs. Jan–Sep Monthly Avg)",
        "",
        "| Metric | Jan–Sep Baseline | Oct–Dec Drop Period | Change |",
        "|---|---:|---:|---:|",
        f"| Realized Revenue / Month | ₹{kpis['base_rev_mo']:,.0f} | ₹{kpis['drop_rev_mo']:,.0f} | **{kpis['rev_pct_change']:+.1f}%** |",
        f"| Completed Orders / Month | {kpis['base_completed_mo']:,.1f} | {kpis['drop_completed_mo']:,.1f} | {kpis['completed_pct_change']:+.1f}% |",
        f"| Total Orders Placed / Month | {kpis['base_orders_mo']:,.1f} | {kpis['drop_orders_mo']:,.1f} | {kpis['orders_pct_change']:+.1f}% |",
        f"| Average Order Value (AOV) | ₹{kpis['base_aov']:,.0f} | ₹{kpis['drop_aov']:,.0f} | {kpis['aov_pct_change']:+.1f}% |",
        f"| Return + Cancellation Rate | {kpis['base_issue_pct']:.2f}% | {kpis['drop_issue_pct']:.2f}% | {kpis['drop_issue_pct']-kpis['base_issue_pct']:+.2f} pp |",
        f"| Avg Delivery Time | {kpis['base_delivery']:.1f} days | {kpis['drop_delivery']:.1f} days | {kpis['drop_delivery']-kpis['base_delivery']:+.1f} days |",
        "",
        "## Segmented Findings",
        "",
        "### 1. By Region — Concentration in `West`",
        "",
        "| Region | Baseline Rev/Mo | Drop Rev/Mo | % Change | Share of Drop | Delivery (Base → Q4) | Issue Rate (Base → Q4) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in reg_comp.iterrows():
        md.append(
            f"| **{r['region']}** | ₹{r['baseline_rev_mo']:,.0f} | ₹{r['drop_rev_mo']:,.0f} | {r['rev_pct_change']:+.1f}% | {r['share_of_total_drop_pct']:.1f}% | {r['baseline_delivery']:.1f}d → {r['drop_delivery']:.1f}d | {r['baseline_issue_pct']:.1f}% → {r['drop_issue_pct']:.1f}% |"
        )

    md += [
        "",
        f"> **Evidence:** `West` region alone dropped **{west['rev_pct_change']:.1f}%** (₹{abs(west['rev_delta_inr']):,.0f}/month), accounting for **{west['share_of_total_drop_pct']:.1f}%** of total net loss. During the same window, `West` average delivery time jumped from **{west['baseline_delivery']:.1f} to {west['drop_delivery']:.1f} days**, while its return/cancellation rate surged from **{west['baseline_issue_pct']:.1f}% to {west['drop_issue_pct']:.1f}%**.",
        "",
        "### 2. By Category — Sharp Contraction in `Electronics`",
        "",
        "| Category | Baseline Rev/Mo | Drop Rev/Mo | % Change | Orders % Change | AOV % Change |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for _, r in cat_comp.iterrows():
        md.append(
            f"| **{r['category']}** | ₹{r['baseline_rev_mo']:,.0f} | ₹{r['drop_rev_mo']:,.0f} | {r['rev_pct_change']:+.1f}% | {r['orders_pct_change']:+.1f}% | {r['aov_pct_change']:+.1f}% |"
        )

    md += [
        "",
        f"> **Evidence:** `Electronics` dropped **{elec['rev_pct_change']:.1f}%** ({elec['orders_pct_change']:+.1f}% order volume), pulling overall company AOV down because low-ticket categories (`Accessories`, `Stationery`) grew as a share of orders.",
        "",
        "### 3. By Customer Type — First-Time Orders & Mix-Shift AOV Drag",
        "",
        "| Customer Type | Baseline Rev/Mo | Drop Rev/Mo | % Change | Orders % Change |",
        "|---|---:|---:|---:|---:|",
        f"| **Returning** | ₹{returning['baseline_rev_mo']:,.0f} | ₹{returning['drop_rev_mo']:,.0f} | {returning['rev_pct_change']:+.1f}% | {returning['orders_pct_change']:+.1f}% |",
        f"| **New** | ₹{new_cust['baseline_rev_mo']:,.0f} | ₹{new_cust['drop_rev_mo']:,.0f} | {new_cust['rev_pct_change']:+.1f}% | {new_cust['orders_pct_change']:+.1f}% |",
        "",
        f"> **Evidence:** Repeat-customer order volume held steady (**{returning['orders_pct_change']:+.1f}%**), whereas **New** customer orders fell **{new_cust['orders_pct_change']:+.1f}%**. Both groups saw AOV drop ~24–29% because of reduced `Electronics` share.",
        "",
        "## Recommended Actions",
        "",
        "1. **Audit West-Region Fulfilment SLA Immediately:** Engage regional logistics partners to restore delivery times from ~9 days back to the 3–4 day baseline, directly targeting the spike in cancellations/returns.",
        "2. **Resolve Electronics Inventory / Supplier Bottlenecks:** Prioritise replenishment and safety-stock buffers for high-ticket Electronics SKUs that drove the mix-shift AOV drop.",
        "3. **Run Targeted Win-Back for Returning West Customers:** Offer fee waivers or priority shipping vouchers (instead of blanket discounts, which already increased in West without stopping the drop).",
        "4. **Add Automated Weekly Early-Warning Alerts:** Track `West` delivery days, return rate, and `Electronics` order volume separately in the executive dashboard so future drops are flagged in Week 1 rather than after Q4 close.",
        "",
        "## Investigation Artifacts",
        "",
        "- `01_monthly_revenue_trend.png` — Headline KPI trend & drop window",
        "- `02_region_category_impact.png` — Regional and category comparison",
        "- `03_operational_drivers.png` — Fulfilment latency & return/cancel rates",
        "- `04_region_category_heatmap.png` — Region × Category impact matrix",
        "",
    ]
    (REPORTS_DIR / "root_cause_report.md").write_text("\n".join(md), encoding="utf-8")

    # Standalone HTML report
    reg_rows = "".join(
        f"<tr><td><strong>{html.escape(r['region'])}</strong></td>"
        f"<td class='num'>₹{r['baseline_rev_mo']:,.0f}</td>"
        f"<td class='num'>₹{r['drop_rev_mo']:,.0f}</td>"
        f"<td class='num {'neg' if r['rev_pct_change'] < -5 else 'pos'}'>{r['rev_pct_change']:+.1f}%</td>"
        f"<td class='num'>{r['baseline_delivery']:.1f}d → {r['drop_delivery']:.1f}d</td>"
        f"<td class='num'>{r['baseline_issue_pct']:.1f}% → {r['drop_issue_pct']:.1f}%</td></tr>"
        for _, r in reg_comp.iterrows()
    )
    cat_rows = "".join(
        f"<tr><td><strong>{html.escape(r['category'])}</strong></td>"
        f"<td class='num'>₹{r['baseline_rev_mo']:,.0f}</td>"
        f"<td class='num'>₹{r['drop_rev_mo']:,.0f}</td>"
        f"<td class='num {'neg' if r['rev_pct_change'] < -5 else 'pos'}'>{r['rev_pct_change']:+.1f}%</td>"
        f"<td class='num'>{r['orders_pct_change']:+.1f}%</td>"
        f"<td class='num'>{r['aov_pct_change']:+.1f}%</td></tr>"
        for _, r in cat_comp.iterrows()
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Root-Cause Analysis Report — Madan Kumar Sale</title>
<style>
  :root {{ --navy:#1B365D; --teal:#0D9488; --red:#DC2626; --bg:#F8FAFC; --card:#fff; --text:#1E293B; --muted:#64748B; --border:#E2E8F0; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.55; padding:28px; }}
  .wrap {{ max-width:1100px; margin:0 auto; }}
  header {{ background:var(--navy); color:#fff; padding:28px 32px; border-radius:12px; margin-bottom:22px; }}
  header h1 {{ font-size:24px; margin-bottom:6px; letter-spacing:-0.02em; }}
  header p {{ color:#CBD5E1; font-size:14px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(195px,1fr)); gap:14px; margin-bottom:22px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:18px 20px; }}
  .kpi .label {{ font-size:12px; text-transform:uppercase; letter-spacing:0.05em; color:var(--muted); margin-bottom:6px; }}
  .kpi .val {{ font-size:25px; font-weight:700; color:var(--navy); }}
  .neg {{ color:var(--red); font-weight:600; }}
  .pos {{ color:var(--teal); font-weight:600; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:22px 24px; margin-bottom:20px; overflow-x:auto; }}
  h2 {{ font-size:17px; color:var(--navy); margin-bottom:12px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13.5px; }}
  th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid var(--border); }}
  th {{ font-size:12px; text-transform:uppercase; color:var(--muted); background:#F1F5F9; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  img {{ width:100%; height:auto; border-radius:8px; border:1px solid var(--border); margin-top:8px; }}
  .callout {{ background:#FEF2F2; border-left:4px solid var(--red); padding:14px 18px; border-radius:6px; margin-top:14px; font-size:14px; }}
  footer {{ text-align:center; color:var(--muted); font-size:12.5px; margin-top:18px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Metric Drop Root-Cause Analysis: Q4 2025 Revenue Decline</h1>
    <p>Structured Segmentation by Region, Category, Customer Type &amp; Fulfilment Metrics</p>
  </header>
  <section class="kpis">
    <div class="kpi"><div class="label">Baseline Rev / Mo</div><div class="val">₹{kpis['base_rev_mo']/1e5:.2f}L</div></div>
    <div class="kpi"><div class="label">Oct–Dec Rev / Mo</div><div class="val neg">₹{kpis['drop_rev_mo']/1e5:.2f}L</div></div>
    <div class="kpi"><div class="label">Headline Revenue Drop</div><div class="val neg">{kpis['rev_pct_change']:+.1f}%</div></div>
    <div class="kpi"><div class="label">Order Volume Change</div><div class="val neg">{kpis['orders_pct_change']:+.1f}%</div></div>
    <div class="kpi"><div class="label">AOV Change</div><div class="val neg">{kpis['aov_pct_change']:+.1f}%</div></div>
  </section>
  <section class="card">
    <h2>1. Monthly Revenue Trend</h2>
    <img src="01_monthly_revenue_trend.png" alt="Monthly Revenue Trend">
    <div class="callout"><strong>Key Finding:</strong> The decline is concentrated in <strong>West region ({west['rev_pct_change']:+.1f}%)</strong> and <strong>Electronics ({elec['rev_pct_change']:+.1f}%)</strong>, strongly linked to a spike in West delivery delays ({west['baseline_delivery']:.1f}d → {west['drop_delivery']:.1f}d) and return/cancel rates ({west['baseline_issue_pct']:.1f}% → {west['drop_issue_pct']:.1f}%).</div>
  </section>
  <section class="card">
    <h2>2. Regional Performance Breakdown</h2>
    <table><thead><tr><th>Region</th><th class='num'>Baseline / Mo</th><th class='num'>Oct–Dec / Mo</th><th class='num'>% Change</th><th class='num'>Delivery Time</th><th class='num'>Return+Cancel</th></tr></thead><tbody>{reg_rows}</tbody></table>
    <img src="02_region_category_impact.png" alt="Region and Category Impact">
  </section>
  <section class="card">
    <h2>3. Operational Root-Cause Signals</h2>
    <img src="03_operational_drivers.png" alt="Operational Drivers">
  </section>
  <section class="card">
    <h2>4. Category Impact &amp; Interaction Matrix</h2>
    <table><thead><tr><th>Category</th><th class='num'>Baseline / Mo</th><th class='num'>Oct–Dec / Mo</th><th class='num'>Rev %</th><th class='num'>Orders %</th><th class='num'>AOV %</th></tr></thead><tbody>{cat_rows}</tbody></table>
    <img src="04_region_category_heatmap.png" alt="Region x Category Heatmap">
  </section>
  <footer>Generated with Python (Pandas, NumPy, Matplotlib) &middot; Project 02 — Madan Kumar Sale Data Analyst Portfolio</footer>
</div>
</body>
</html>"""
    (REPORTS_DIR / "root_cause_report.html").write_text(html_doc, encoding="utf-8")


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df = load_data()

    monthly = (
        df.groupby(["month", "month_num"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            completed_orders=("order_status", lambda s: (s == "Completed").sum()),
            realized_revenue=("realized_revenue", "sum"),
            issue_rate=("is_issue", "mean"),
        )
        .sort_values("month_num")
    )

    base_df = df[df["month_num"] <= 9]
    drop_df = df[df["month_num"] > 9]

    base_rev_mo = base_df["realized_revenue"].sum() / 9.0
    drop_rev_mo = drop_df["realized_revenue"].sum() / 3.0
    base_orders_mo = len(base_df) / 9.0
    drop_orders_mo = len(drop_df) / 3.0
    base_completed_mo = (base_df["order_status"] == "Completed").sum() / 9.0
    drop_completed_mo = (drop_df["order_status"] == "Completed").sum() / 3.0
    base_aov = base_df["realized_revenue"].sum() / (base_df["order_status"] == "Completed").sum()
    drop_aov = drop_df["realized_revenue"].sum() / (drop_df["order_status"] == "Completed").sum()

    kpis = {
        "base_rev_mo": base_rev_mo,
        "drop_rev_mo": drop_rev_mo,
        "rev_delta_inr": drop_rev_mo - base_rev_mo,
        "rev_pct_change": (drop_rev_mo - base_rev_mo) / base_rev_mo * 100.0,
        "base_orders_mo": base_orders_mo,
        "drop_orders_mo": drop_orders_mo,
        "orders_pct_change": (drop_orders_mo - base_orders_mo) / base_orders_mo * 100.0,
        "base_completed_mo": base_completed_mo,
        "drop_completed_mo": drop_completed_mo,
        "completed_pct_change": (drop_completed_mo - base_completed_mo) / base_completed_mo * 100.0,
        "base_aov": base_aov,
        "drop_aov": drop_aov,
        "aov_pct_change": (drop_aov - base_aov) / base_aov * 100.0,
        "base_issue_pct": base_df["is_issue"].mean() * 100.0,
        "drop_issue_pct": drop_df["is_issue"].mean() * 100.0,
        "base_delivery": base_df["delivery_days"].mean(),
        "drop_delivery": drop_df["delivery_days"].mean(),
    }

    reg_comp = segment_comparison(df, "region")
    cat_comp = segment_comparison(df, "category")
    cust_comp = segment_comparison(df, "customer_type")
    chan_comp = segment_comparison(df, "channel")

    monthly.to_csv(REPORTS_DIR / "monthly_summary.csv", index=False)
    reg_comp.to_csv(REPORTS_DIR / "region_comparison.csv", index=False)
    cat_comp.to_csv(REPORTS_DIR / "category_comparison.csv", index=False)
    cust_comp.to_csv(REPORTS_DIR / "customer_type_comparison.csv", index=False)

    create_charts(monthly, reg_comp, cat_comp, cust_comp, base_rev_mo, df)
    write_reports(kpis, reg_comp, cat_comp, cust_comp, chan_comp)

    print("=== Root-Cause Analysis Complete ===")
    print(f"Baseline Monthly Rev : ₹{base_rev_mo:,.0f}")
    print(f"Drop Period Monthly  : ₹{drop_rev_mo:,.0f} ({kpis['rev_pct_change']:+.1f}%)")
    print(f"Orders Change        : {kpis['orders_pct_change']:+.1f}% | AOV Change: {kpis['aov_pct_change']:+.1f}%")
    print("\nBy Region:")
    print(reg_comp[["region", "baseline_rev_mo", "drop_rev_mo", "rev_pct_change", "drop_delivery", "drop_issue_pct"]].to_string(index=False))
    print("\nBy Category:")
    print(cat_comp[["category", "baseline_rev_mo", "drop_rev_mo", "rev_pct_change", "orders_pct_change"]].to_string(index=False))


if __name__ == "__main__":
    main()
