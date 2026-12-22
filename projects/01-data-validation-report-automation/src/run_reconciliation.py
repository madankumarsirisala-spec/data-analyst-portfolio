"""Automated Data Validation & Reconciliation Report Pipeline.

End-to-end recurring workflow that:
1. Loads orders_erp.csv and payments_gateway.csv into SQLite.
2. Executes SQL validation checks (sql/02_reconciliation_checks.sql).
3. Computes reconciliation KPIs (clean match rate, exception counts, variance).
4. Saves charts, Excel multi-sheet exception workbook, CSV log, Markdown summary,
   and an executive-ready HTML summary report.
"""

from __future__ import annotations

import html
import sqlite3
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
SQL_DIR = PROJECT_DIR / "sql"
REPORTS_DIR = PROJECT_DIR / "reports"
DB_PATH = REPORTS_DIR / "reconciliation.db"

PALETTE = {
    "navy": "#1B365D",
    "teal": "#0D9488",
    "blue": "#2563EB",
    "amber": "#D97706",
    "red": "#DC2626",
    "slate": "#475569",
    "light": "#F1F5F9",
    "border": "#CBD5E1",
}


def load_data_to_sqlite(conn: sqlite3.Connection) -> tuple[pd.DataFrame, pd.DataFrame]:
    schema_sql = (SQL_DIR / "01_schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema_sql)

    erp_df = pd.read_csv(DATA_DIR / "orders_erp.csv", dtype={"order_id": str, "customer_id": str})
    gw_df = pd.read_csv(DATA_DIR / "payments_gateway.csv", dtype={"transaction_id": str, "order_id": str, "customer_id": str})

    erp_df["order_amount"] = pd.to_numeric(erp_df["order_amount"], errors="coerce")
    gw_df["settled_amount"] = pd.to_numeric(gw_df["settled_amount"], errors="coerce")
    gw_df["gateway_fee"] = pd.to_numeric(gw_df["gateway_fee"], errors="coerce")

    erp_df.to_sql("orders_erp", conn, if_exists="append", index=False)
    gw_df.to_sql("payments_gateway", conn, if_exists="append", index=False)
    return erp_df, gw_df


def run_sql_reconciliation(conn: sqlite3.Connection) -> tuple[pd.DataFrame, pd.DataFrame]:
    checks_sql = (SQL_DIR / "02_reconciliation_checks.sql").read_text(encoding="utf-8")
    # Run view creation statement and then query summary & full exceptions
    view_part = checks_sql.split("-- 2. Summary Aggregation")[0]
    conn.executescript(view_part)

    exceptions_df = pd.read_sql_query(
        """
        SELECT *
        FROM vw_reconciliation_exceptions
        ORDER BY
            CASE severity WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
            exception_type,
            order_id
        """,
        conn,
    )

    summary_df = pd.read_sql_query(
        """
        SELECT
            exception_type,
            severity,
            COUNT(*) AS exception_count,
            ROUND(SUM(ABS(COALESCE(amount_variance, 0))), 2) AS total_abs_variance_inr
        FROM vw_reconciliation_exceptions
        GROUP BY exception_type, severity
        ORDER BY
            CASE severity WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
            exception_count DESC
        """,
        conn,
    )
    return exceptions_df, summary_df


def generate_charts(summary_df: pd.DataFrame, exceptions_df: pd.DataFrame, kpis: dict) -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": PALETTE["border"],
        "axes.linewidth": 0.8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })

    # Chart 1: Exceptions by Type & Severity
    fig, ax = plt.subplots(figsize=(10, 5.2))
    plot_df = summary_df.sort_values("exception_count", ascending=True)
    sev_color = {"High": PALETTE["red"], "Medium": PALETTE["amber"], "Low": PALETTE["blue"]}
    colors = [sev_color.get(s, PALETTE["slate"]) for s in plot_df["severity"]]

    dup_types = set(plot_df["exception_type"][plot_df["exception_type"].duplicated()])
    labels = [
        f"{t.replace('_', ' ').title()} ({s})" if t in dup_types else t.replace("_", " ").title()
        for t, s in zip(plot_df["exception_type"], plot_df["severity"])
    ]
    bars = ax.barh(labels, plot_df["exception_count"], color=colors, height=0.62)

    for bar, count in zip(bars, plot_df["exception_count"]):
        ax.text(
            bar.get_width() + 0.6,
            bar.get_y() + bar.get_height() / 2,
            f"{int(count)}",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#1E293B",
        )

    ax.set_title("Data Quality Exceptions by Type & Severity", fontsize=13.5, fontweight="bold", color=PALETTE["navy"], pad=14, loc="left")
    ax.set_xlabel("Number of Flagged Records", fontsize=10, color=PALETTE["slate"])
    ax.set_xlim(0, plot_df["exception_count"].max() * 1.18)
    ax.grid(axis="x", linestyle="--", alpha=0.35, color=PALETTE["border"])
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    from matplotlib.patches import Patch
    legend_handles = [
        Patch(facecolor=PALETTE["red"], label="High Severity"),
        Patch(facecolor=PALETTE["amber"], label="Medium Severity"),
        Patch(facecolor=PALETTE["blue"], label="Low Severity"),
    ]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True, facecolor="white", edgecolor=PALETTE["border"], fontsize=9)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "exceptions_by_type.png", dpi=160)
    plt.close(fig)

    # Chart 2: Clean Match vs Exception Rate + Financial Variance by Region
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4))

    sizes = [kpis["clean_orders"], kpis["orders_with_exceptions"]]
    pie_labels = [
        f"Cleanly Reconciled\n{kpis['clean_orders']:,} ({kpis['clean_match_rate']:.1f}%)",
        f"Flagged Exceptions\n{kpis['orders_with_exceptions']:,} ({100 - kpis['clean_match_rate']:.1f}%)",
    ]
    wedges, _ = ax1.pie(
        sizes,
        colors=[PALETTE["teal"], PALETTE["red"]],
        startangle=90,
        wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2},
    )
    ax1.legend(wedges, pie_labels, loc="lower center", bbox_to_anchor=(0.5, -0.18), ncol=1, frameon=False, fontsize=9.5)
    ax1.text(0, 0, f"{kpis['clean_match_rate']:.1f}%\nMatch", ha="center", va="center", fontsize=14, fontweight="bold", color=PALETTE["navy"])
    ax1.set_title("Overall Reconciliation Health", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=10)

    reg_df = (
        exceptions_df.dropna(subset=["region"])
        .groupby("region", as_index=False)
        .agg(exc_count=("order_id", "count"))
        .sort_values("exc_count", ascending=False)
    )
    bars2 = ax2.bar(reg_df["region"], reg_df["exc_count"], color=PALETTE["navy"], width=0.55)
    for b, v in zip(bars2, reg_df["exc_count"]):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{int(v)}", ha="center", fontsize=9.5, fontweight="bold", color="#1E293B")
    ax2.set_title("Flagged Exceptions by Region", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=10)
    ax2.set_ylabel("Exception Flags", fontsize=9.5, color=PALETTE["slate"])
    ax2.set_ylim(0, reg_df["exc_count"].max() * 1.2)
    ax2.grid(axis="y", linestyle="--", alpha=0.35, color=PALETTE["border"])
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "reconciliation_overview.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def export_excel_report(
    kpis: dict,
    summary_df: pd.DataFrame,
    exceptions_df: pd.DataFrame,
    out_path: Path,
) -> None:
    kpi_rows = [
        {"Metric": "Total ERP Rows", "Value": kpis["erp_rows"]},
        {"Metric": "Total Gateway Rows", "Value": kpis["gw_rows"]},
        {"Metric": "Unique Orders Evaluated", "Value": kpis["unique_orders"]},
        {"Metric": "Cleanly Reconciled Orders", "Value": kpis["clean_orders"]},
        {"Metric": "Orders with >= 1 Exception", "Value": kpis["orders_with_exceptions"]},
        {"Metric": "Clean Match Rate (%)", "Value": round(kpis["clean_match_rate"], 2)},
        {"Metric": "Total Exception Flags Raised", "Value": kpis["total_flags"]},
        {"Metric": "High Severity Flags", "Value": kpis["high_severity"]},
        {"Metric": "ERP Total Amount (INR)", "Value": round(kpis["erp_total"], 2)},
        {"Metric": "Gateway Total Settled (INR)", "Value": round(kpis["gw_total"], 2)},
        {"Metric": "Net Variance (INR)", "Value": round(kpis["net_variance"], 2)},
        {"Metric": "Absolute Flagged Variance (INR)", "Value": round(kpis["abs_flagged_variance"], 2)},
    ]
    kpi_df = pd.DataFrame(kpi_rows)

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        kpi_df.to_excel(writer, sheet_name="Executive_KPIs", index=False)
        summary_df.to_excel(writer, sheet_name="Exception_Summary", index=False)
        exceptions_df.to_excel(writer, sheet_name="Exception_Log", index=False)
        exceptions_df[exceptions_df["severity"] == "High"].to_excel(writer, sheet_name="High_Severity_Queue", index=False)

        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            ws.freeze_panes = "A2"
            for col in ws.columns:
                max_len = max(len(str(cell.value)) if cell.value is not None else 0 for cell in col)
                col_letter = col[0].column_letter
                ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 48)


def export_markdown_and_html(
    kpis: dict,
    summary_df: pd.DataFrame,
    exceptions_df: pd.DataFrame,
    run_ts: str,
) -> None:
    md_lines = [
        "# Automated Reconciliation Summary Report",
        "",
        f"**Run Timestamp:** {run_ts}  ",
        "**Sources Reconciled:** `orders_erp.csv` (ERP Ledger) vs. `payments_gateway.csv` (Payment Gateway)  ",
        "",
        "## Executive KPIs",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Total ERP Rows | {kpis['erp_rows']:,} |",
        f"| Total Gateway Rows | {kpis['gw_rows']:,} |",
        f"| Unique Orders Evaluated | {kpis['unique_orders']:,} |",
        f"| Cleanly Reconciled Orders | {kpis['clean_orders']:,} |",
        f"| Clean Match Rate | **{kpis['clean_match_rate']:.2f}%** |",
        f"| Orders Flagged with Exceptions | {kpis['orders_with_exceptions']:,} |",
        f"| Total Exception Flags Raised | {kpis['total_flags']:,} |",
        f"| High-Severity Flags | {kpis['high_severity']:,} |",
        f"| ERP Total Order Value | ₹{kpis['erp_total']:,.2f} |",
        f"| Gateway Total Settled Value | ₹{kpis['gw_total']:,.2f} |",
        f"| Net Variance (Gateway - ERP) | ₹{kpis['net_variance']:,.2f} |",
        "",
        "## Exception Breakdown",
        "",
        "| Exception Type | Severity | Flag Count | Total Abs Variance (INR) |",
        "|---|---|---:|---:|",
    ]
    for _, row in summary_df.iterrows():
        md_lines.append(
            f"| `{row['exception_type']}` | {row['severity']} | {int(row['exception_count'])} | ₹{row['total_abs_variance_inr']:,.2f} |"
        )

    md_lines += [
        "",
        "## Recommended Operational Actions",
        "",
        "1. **Resolve High-Severity Unmatched & Orphan Records First:** Investigate `MISSING_IN_GATEWAY` and `ORPHAN_IN_GATEWAY` items with Finance Ops to eliminate unrecorded revenue or unlinked settlements.",
        "2. **Deduplicate Upstream Feeds:** Enforce unique constraints on `order_id` in the ERP export job and add idempotency checks for payment gateway webhook retries.",
        "3. **Correct Fee-Netting & Currency Mapping:** Review `AMOUNT_MISMATCH` and `CURRENCY_MISMATCH` exceptions where gateway fees were netted prior to gross settlement reporting.",
        "4. **Tighten Mandatory Field Validation:** Block export rows with blank `customer_id`, `order_date`, `order_amount`, or `settlement_date` at source ingestion.",
        "",
    ]
    (REPORTS_DIR / "reconciliation_summary.md").write_text("\n".join(md_lines), encoding="utf-8")

    # Build clean standalone HTML summary report
    rows_html = []
    for _, row in summary_df.iterrows():
        sev = row["severity"]
        badge_cls = "badge-high" if sev == "High" else ("badge-med" if sev == "Medium" else "badge-low")
        rows_html.append(
            f"<tr><td><code>{html.escape(str(row['exception_type']))}</code></td>"
            f"<td><span class='badge {badge_cls}'>{html.escape(sev)}</span></td>"
            f"<td class='num'>{int(row['exception_count'])}</td>"
            f"<td class='num'>₹{row['total_abs_variance_inr']:,.2f}</td></tr>"
        )

    sample_exc = exceptions_df.head(15)
    exc_rows_html = []
    for _, r in sample_exc.iterrows():
        sev = str(r["severity"])
        badge_cls = "badge-high" if sev == "High" else ("badge-med" if sev == "Medium" else "badge-low")
        erp_amt = "—" if pd.isna(r["order_amount"]) else f"₹{r['order_amount']:,.2f}"
        gw_amt = "—" if pd.isna(r["settled_amount"]) else f"₹{r['settled_amount']:,.2f}"
        exc_rows_html.append(
            f"<tr><td><code>{html.escape(str(r['order_id']))}</code></td>"
            f"<td>{html.escape(str(r['exception_type']))}</td>"
            f"<td><span class='badge {badge_cls}'>{html.escape(sev)}</span></td>"
            f"<td class='num'>{erp_amt}</td>"
            f"<td class='num'>{gw_amt}</td>"
            f"<td>{html.escape(str(r['details']))}</td></tr>"
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Reconciliation Summary Report — Madan Kumar Sale</title>
<style>
  :root {{ --navy:#1B365D; --teal:#0D9488; --red:#DC2626; --amber:#D97706; --blue:#2563EB; --bg:#F8FAFC; --card:#FFFFFF; --text:#1E293B; --muted:#64748B; --border:#E2E8F0; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; background:var(--bg); color:var(--text); line-height:1.55; padding:28px; }}
  .wrap {{ max-width:1120px; margin:0 auto; }}
  header {{ background:var(--navy); color:#fff; padding:28px 32px; border-radius:12px; margin-bottom:24px; }}
  header h1 {{ font-size:24px; letter-spacing:-0.02em; margin-bottom:6px; }}
  header p {{ color:#CBD5E1; font-size:14px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:14px; margin-bottom:24px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:18px 20px; }}
  .kpi .label {{ font-size:12px; text-transform:uppercase; letter-spacing:0.05em; color:var(--muted); margin-bottom:6px; }}
  .kpi .val {{ font-size:26px; font-weight:700; color:var(--navy); }}
  .kpi .val.good {{ color:var(--teal); }}
  .kpi .val.warn {{ color:var(--red); }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:22px 24px; margin-bottom:20px; overflow-x:auto; }}
  h2 {{ font-size:17px; color:var(--navy); margin-bottom:14px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13.5px; }}
  th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid var(--border); }}
  th {{ font-size:12px; text-transform:uppercase; letter-spacing:0.04em; color:var(--muted); background:#F1F5F9; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:99px; font-size:11.5px; font-weight:600; }}
  .badge-high {{ background:#FEE2E2; color:#991B1B; }}
  .badge-med {{ background:#FEF3C7; color:#92400E; }}
  .badge-low {{ background:#DBEAFE; color:#1E40AF; }}
  .charts {{ display:grid; grid-template-columns:1fr; gap:18px; margin-bottom:20px; }}
  .charts img {{ width:100%; height:auto; border-radius:8px; border:1px solid var(--border); }}
  code {{ background:#F1F5F9; padding:2px 5px; border-radius:4px; font-size:12.5px; color:#0F172A; }}
  footer {{ text-align:center; color:var(--muted); font-size:12.5px; margin-top:20px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Automated Data Reconciliation &amp; Exception Report</h1>
    <p>ERP Orders vs. Payment Gateway Settlements &nbsp;|&nbsp; Generated: {html.escape(run_ts)}</p>
  </header>
  <section class="kpis">
    <div class="kpi"><div class="label">Unique Orders</div><div class="val">{kpis['unique_orders']:,}</div></div>
    <div class="kpi"><div class="label">Clean Match Rate</div><div class="val good">{kpis['clean_match_rate']:.1f}%</div></div>
    <div class="kpi"><div class="label">Flagged Exceptions</div><div class="val warn">{kpis['total_flags']:,}</div></div>
    <div class="kpi"><div class="label">High-Severity Flags</div><div class="val warn">{kpis['high_severity']:,}</div></div>
    <div class="kpi"><div class="label">Net Variance</div><div class="val">₹{kpis['net_variance']:,.0f}</div></div>
  </section>
  <section class="card">
    <h2>Summary by Exception Type</h2>
    <table>
      <thead><tr><th>Exception Type</th><th>Severity</th><th class="num">Count</th><th class="num">Abs Variance (INR)</th></tr></thead>
      <tbody>{''.join(rows_html)}</tbody>
    </table>
  </section>
  <section class="charts">
    <div class="card"><h2>Exceptions by Type &amp; Severity</h2><img src="exceptions_by_type.png" alt="Exceptions by Type"></div>
    <div class="card"><h2>Overall Health &amp; Regional Distribution</h2><img src="reconciliation_overview.png" alt="Reconciliation Overview"></div>
  </section>
  <section class="card">
    <h2>Sample Exception Review Queue (Top 15 of {len(exceptions_df):,})</h2>
    <table>
      <thead><tr><th>Order ID</th><th>Exception</th><th>Severity</th><th class="num">ERP Amt</th><th class="num">Gateway Amt</th><th>Details</th></tr></thead>
      <tbody>{''.join(exc_rows_html)}</tbody>
    </table>
  </section>
  <footer>Generated automatically by Python + SQLite pipeline &middot; Project 01 — Madan Kumar Sale Data Analyst Portfolio</footer>
</div>
</body>
</html>"""
    (REPORTS_DIR / "reconciliation_report.html").write_text(html_doc, encoding="utf-8")


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        erp_df, gw_df = load_data_to_sqlite(conn)
        exceptions_df, summary_df = run_sql_reconciliation(conn)

    unique_orders = len(set(erp_df["order_id"].dropna()) | set(gw_df["order_id"].dropna()))
    orders_with_exc = exceptions_df["order_id"].nunique()
    clean_orders = unique_orders - orders_with_exc

    erp_total = float(erp_df["order_amount"].sum(skipna=True))
    gw_total = float(gw_df["settled_amount"].sum(skipna=True))

    kpis = {
        "erp_rows": len(erp_df),
        "gw_rows": len(gw_df),
        "unique_orders": unique_orders,
        "clean_orders": clean_orders,
        "orders_with_exceptions": orders_with_exc,
        "clean_match_rate": (clean_orders / unique_orders * 100.0) if unique_orders else 0.0,
        "total_flags": len(exceptions_df),
        "high_severity": int((exceptions_df["severity"] == "High").sum()),
        "erp_total": erp_total,
        "gw_total": gw_total,
        "net_variance": gw_total - erp_total,
        "abs_flagged_variance": float(exceptions_df["amount_variance"].abs().sum(skipna=True)),
    }

    run_ts = datetime.now().strftime("%Y-%m-%d %H:%M IST")
    exceptions_df.to_csv(REPORTS_DIR / "exception_log.csv", index=False)
    summary_df.to_csv(REPORTS_DIR / "exception_summary.csv", index=False)
    export_excel_report(kpis, summary_df, exceptions_df, REPORTS_DIR / "reconciliation_report.xlsx")
    generate_charts(summary_df, exceptions_df, kpis)
    export_markdown_and_html(kpis, summary_df, exceptions_df, run_ts)

    print("=== Reconciliation Complete ===")
    print(f"Unique orders evaluated : {kpis['unique_orders']:,}")
    print(f"Cleanly reconciled      : {kpis['clean_orders']:,} ({kpis['clean_match_rate']:.2f}%)")
    print(f"Orders with exceptions  : {kpis['orders_with_exceptions']:,}")
    print(f"Total exception flags   : {kpis['total_flags']:,} (High: {kpis['high_severity']:,})")
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()
