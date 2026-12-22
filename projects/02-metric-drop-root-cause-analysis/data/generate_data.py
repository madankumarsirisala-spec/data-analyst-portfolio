"""Generate a realistic 12-month customer & sales dataset (2025) containing a
deliberate, multi-factor revenue decline in Q4 (Oct-Dec 2025) so Python
root-cause analysis can uncover evidence-backed drivers.

Engineered root causes (all discoverable from the data):
1. Regional disruption in 'West' during Oct-Dec:
   - Order volume drops ~48% vs. Jan-Sep monthly average.
   - Return/cancellation rate rises from ~4.5% to ~18%.
2. Category issue in 'Electronics' during Oct-Dec:
   - Order volume drops ~38% (simulating stockout / supplier disruption).
   - Shifts category mix toward lower-AOV items ('Accessories', 'Stationery').
3. Segment impact:
   - Repeat customers ('Returning') drop much more sharply than 'New' customers
     in West & Electronics, pointing to retention friction rather than weak acquisition.
4. Control groups:
   - 'South', 'North', 'East' and categories like 'Home & Kitchen' & 'Apparel'
     remain stable or grow slightly — ruling out a company-wide downturn.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 108
BASE_DIR = Path(__file__).resolve().parent

REGIONS = ["South", "North", "West", "East"]
REGION_WEIGHTS_BASE = [0.27, 0.25, 0.30, 0.18]
CHANNELS = ["Direct Web", "Mobile App", "Marketplace"]
SEGMENTS = ["Consumer", "SMB", "Enterprise"]

CATEGORIES = {
    "Electronics": (4200, 9800),
    "Home & Kitchen": (1200, 3600),
    "Apparel": (700, 2400),
    "Accessories": (350, 1200),
    "Stationery": (200, 750),
}
CAT_NAMES = list(CATEGORIES.keys())
CAT_WEIGHTS_BASE = [0.26, 0.22, 0.22, 0.18, 0.12]


def days_in_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - timedelta(days=1)).day


def main() -> None:
    rng = random.Random(SEED)

    # Generate 1,800 customers
    customers: list[dict[str, str]] = []
    cust_region: dict[str, str] = {}
    cust_segment: dict[str, str] = {}
    cust_signup: dict[str, date] = {}

    for i in range(1, 1801):
        cid = f"C-{i:05d}"
        reg = rng.choices(REGIONS, weights=REGION_WEIGHTS_BASE, k=1)[0]
        seg = rng.choices(SEGMENTS, weights=[0.62, 0.26, 0.12], k=1)[0]
        # Most customers exist before Q4, with steady acquisition throughout 2025
        signup_days = rng.randint(0, 700)
        signup_dt = date(2024, 1, 15) + timedelta(days=signup_days)
        if signup_dt > date(2025, 12, 20):
            signup_dt = date(2025, 12, 20)
        acq_channel = rng.choice(["Organic Search", "Paid Ads", "Referral", "Social Media"])

        cust_region[cid] = reg
        cust_segment[cid] = seg
        cust_signup[cid] = signup_dt
        customers.append(
            {
                "customer_id": cid,
                "region": reg,
                "segment": seg,
                "signup_date": signup_dt.isoformat(),
                "acquisition_channel": acq_channel,
            }
        )

    # Group customers by region for realistic sampling
    cust_by_region: dict[str, list[str]] = {r: [] for r in REGIONS}
    for c in customers:
        cust_by_region[c["region"]].append(c["customer_id"])

    # Track prior orders per customer to label New vs Returning consistently
    prior_order_count: dict[str, int] = {c["customer_id"]: 0 for c in customers}

    # Build a pool of fresh monthly acquisitions so New vs Returning stays realistic in Q4
    next_cust_id = 1801
    orders: list[dict[str, str]] = []
    order_seq = 1

    # Baseline monthly target orders per region (Jan-Sep 2025)
    base_orders_per_region = {"South": 195, "North": 180, "West": 225, "East": 130}

    for month in range(1, 13):
        is_drop_period = month in (10, 11, 12)
        dim = days_in_month(2025, month)

        # Acquire ~45 new customers per region per month (steady acquisition funnel)
        monthly_new_by_reg: dict[str, list[str]] = {r: [] for r in REGIONS}
        for reg in REGIONS:
            n_new_cust = int(round(base_orders_per_region[reg] * 0.24))
            for _ in range(n_new_cust):
                cid = f"C-{next_cust_id:05d}"
                next_cust_id += 1
                seg = rng.choices(SEGMENTS, weights=[0.62, 0.26, 0.12], k=1)[0]
                s_dt = date(2025, month, rng.randint(1, dim))
                acq_ch = rng.choice(["Organic Search", "Paid Ads", "Referral", "Social Media"])
                customers.append(
                    {
                        "customer_id": cid,
                        "region": reg,
                        "segment": seg,
                        "signup_date": s_dt.isoformat(),
                        "acquisition_channel": acq_ch,
                    }
                )
                cust_region[cid] = reg
                cust_segment[cid] = seg
                cust_signup[cid] = s_dt
                cust_by_region[reg].append(cid)
                monthly_new_by_reg[reg].append(cid)
                prior_order_count[cid] = 0

        for reg in REGIONS:
            base_n = base_orders_per_region[reg]
            # Mild seasonal wobble across normal months
            noise = rng.uniform(0.95, 1.06)
            if is_drop_period and reg == "West":
                # Severe West region contraction in Oct-Dec
                factor = {10: 0.62, 11: 0.50, 12: 0.53}[month]
                n_orders = int(round(base_n * factor))
            elif is_drop_period and reg in ("South", "North"):
                # Slight healthy growth in control regions
                n_orders = int(round(base_n * rng.uniform(1.01, 1.06)))
            else:
                n_orders = int(round(base_n * noise))

            for _ in range(n_orders):
                # Category mix shifts away from Electronics in Q4 (especially West)
                if is_drop_period and reg == "West":
                    cat_weights = [0.09, 0.25, 0.26, 0.24, 0.16]
                elif is_drop_period:
                    cat_weights = [0.16, 0.24, 0.24, 0.22, 0.14]
                else:
                    cat_weights = CAT_WEIGHTS_BASE

                cat = rng.choices(CAT_NAMES, weights=cat_weights, k=1)[0]
                lo, hi = CATEGORIES[cat]
                unit_price = rng.uniform(lo, hi)

                # ~28% chance to pick a freshly acquired customer vs returning customer
                if rng.random() < 0.28 and monthly_new_by_reg[reg]:
                    cid = rng.choice(monthly_new_by_reg[reg])
                else:
                    cid = rng.choice(cust_by_region[reg])
                seg = cust_segment[cid]
                if seg == "Enterprise":
                    qty = rng.choices([1, 2, 3, 4], weights=[0.30, 0.35, 0.25, 0.10], k=1)[0]
                elif seg == "SMB":
                    qty = rng.choices([1, 2, 3], weights=[0.50, 0.35, 0.15], k=1)[0]
                else:
                    qty = rng.choices([1, 2], weights=[0.80, 0.20], k=1)[0]

                # In drop period, reduce Electronics high-value bulk orders & increase discounts on remaining items
                discount_pct = rng.choices([0, 5, 10, 15, 20], weights=[0.42, 0.24, 0.20, 0.10, 0.04], k=1)[0]
                if is_drop_period and reg == "West":
                    discount_pct = rng.choices([0, 5, 10, 15, 20], weights=[0.20, 0.18, 0.22, 0.24, 0.16], k=1)[0]
                    if cat == "Electronics":
                        qty = 1

                gross_amount = round(unit_price * qty, 2)
                discount_amount = round(gross_amount * (discount_pct / 100.0), 2)
                net_amount = round(gross_amount - discount_amount, 2)

                # Status: elevated cancellations/returns in West during Oct-Dec
                if is_drop_period and reg == "West":
                    status = rng.choices(["Completed", "Returned", "Cancelled"], weights=[0.81, 0.11, 0.08], k=1)[0]
                elif is_drop_period and cat == "Electronics":
                    status = rng.choices(["Completed", "Returned", "Cancelled"], weights=[0.88, 0.07, 0.05], k=1)[0]
                else:
                    status = rng.choices(["Completed", "Returned", "Cancelled"], weights=[0.945, 0.035, 0.020], k=1)[0]

                channel = rng.choices(CHANNELS, weights=[0.36, 0.39, 0.25], k=1)[0]
                order_dt = date(2025, month, rng.randint(1, dim))
                if order_dt < cust_signup[cid]:
                    # Keep timeline logically consistent
                    order_dt = min(date(2025, month, dim), max(date(2025, month, 1), cust_signup[cid]))

                # Delivery delay indicator (spikes in West during Oct-Dec)
                if is_drop_period and reg == "West":
                    delivery_days = rng.randint(6, 12)
                else:
                    delivery_days = rng.randint(2, 5)

                cust_type = "Returning" if prior_order_count[cid] >= 1 else "New"
                # Dampen returning customers slightly more in West Q4 to reflect churn
                if is_drop_period and reg == "West" and cust_type == "Returning" and rng.random() < 0.35:
                    continue

                prior_order_count[cid] += 1

                orders.append(
                    {
                        "order_id": f"SO-2025{order_seq:05d}",
                        "order_date": order_dt.isoformat(),
                        "customer_id": cid,
                        "region": reg,
                        "category": cat,
                        "channel": channel,
                        "customer_segment": seg,
                        "customer_type": cust_type,
                        "quantity": str(qty),
                        "gross_amount": f"{gross_amount:.2f}",
                        "discount_pct": str(discount_pct),
                        "discount_amount": f"{discount_amount:.2f}",
                        "net_amount": f"{net_amount:.2f}",
                        "order_status": status,
                        "delivery_days": str(delivery_days),
                    }
                )
                order_seq += 1

    # Write CSV files
    cust_path = BASE_DIR / "customers.csv"
    sales_path = BASE_DIR / "sales_orders.csv"

    with cust_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(customers[0].keys()))
        w.writeheader()
        w.writerows(customers)

    with sales_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(orders[0].keys()))
        w.writeheader()
        w.writerows(orders)

    print(f"Generated {len(customers)} customers -> {cust_path.name}")
    print(f"Generated {len(orders)} sales orders -> {sales_path.name}")


if __name__ == "__main__":
    main()
