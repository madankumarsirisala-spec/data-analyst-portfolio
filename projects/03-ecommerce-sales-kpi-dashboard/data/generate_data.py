"""Generate a clean star-schema E-commerce dataset (2025-2026) ready for SQL KPI
querying, Power BI Desktop modeling, and interactive dashboard reporting.

Tables created:
- customers.csv : Customer dimension (1,600 customers)
- products.csv  : Product dimension (40 SKUs across 5 categories)
- orders.csv    : Sales order fact table (~7,500 orders across 12 months)
- shipments.csv : Fulfilment & delivery tracking table (with realistic delays)
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 2026
BASE_DIR = Path(__file__).resolve().parent

CITIES = {
    "South": ["Bengaluru", "Hyderabad", "Chennai", "Kochi"],
    "North": ["Delhi", "Gurugram", "Noida", "Jaipur"],
    "West": ["Mumbai", "Pune", "Ahmedabad", "Surat"],
    "East": ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
}
REGIONS = ["South", "North", "West", "East"]
REGION_WEIGHTS = [0.32, 0.25, 0.28, 0.15]

CATEGORIES = {
    "Electronics": [("Wireless Earbuds", 2499), ("Bluetooth Speaker", 3299), ("Smart Watch", 4999), ("Mechanical Keyboard", 3899), ("USB-C Hub", 1699), ("Portable SSD 1TB", 6499), ("Webcam HD", 2799), ("Power Bank 20000mAh", 2199)],
    "Home & Kitchen": [("Stainless Steel Flask", 899), ("Electric Kettle", 1499), ("French Press", 1299), ("Air Purifier Mini", 5499), ("LED Desk Lamp", 1199), ("Ceramic Dinner Set", 2999), ("Chef Knife Set", 1899), ("Non-Stick Kadai", 1649)],
    "Fashion": [("Cotton Polo Shirt", 999), ("Running Shoes", 2899), ("Denim Jacket", 2499), ("Leather Wallet", 1099), ("Canvas Backpack", 1799), ("Sunglasses UV400", 1299), ("Wool Scarf", 799), ("Casual Chinos", 1599)],
    "Beauty & Care": [("Vitamin C Serum", 799), ("Matte Sunscreen", 549), ("Beard Grooming Kit", 1299), ("Hair Dryer Ionic", 1899), ("Electric Toothbrush", 2199), ("Herbal Body Wash", 449), ("Moisturising Cream", 699), ("Lip Balm Pack", 349)],
    "Books & Office": [("Notebook Set A5", 499), ("Ergonomic Mouse Pad", 649), ("Data Analytics Handbook", 899), ("Laptop Stand Alu", 1599), ("Fountain Pen Set", 1199), ("Desk Organiser", 799), ("Whiteboard Mini", 999), ("SQL Quick Reference", 599)],
}

CARRIERS = ["Delhivery", "BlueDart", "Ecom Express", "Shadowfax"]
CHANNELS = ["Website", "Mobile App", "Marketplace"]
PAYMENTS = ["UPI", "Credit Card", "Debit Card", "Net Banking", "COD"]


def days_in_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - timedelta(days=1)).day


def main() -> None:
    rng = random.Random(SEED)

    # 1. Products dimension
    products: list[dict[str, str]] = []
    prod_lookup: dict[str, dict] = {}
    p_idx = 1
    for cat, items in CATEGORIES.items():
        for name, base_price in items:
            pid = f"P-{p_idx:03d}"
            unit_cost = round(base_price * rng.uniform(0.54, 0.72), 2)
            row = {
                "product_id": pid,
                "product_name": name,
                "category": cat,
                "unit_price": f"{base_price:.2f}",
                "unit_cost": f"{unit_cost:.2f}",
            }
            products.append(row)
            prod_lookup[pid] = {
                "category": cat,
                "unit_price": float(base_price),
                "unit_cost": unit_cost,
            }
            p_idx += 1

    # 2. Customers dimension
    customers: list[dict[str, str]] = []
    cust_ids: list[str] = []
    cust_weights: list[float] = []
    cust_region: dict[str, str] = {}

    for i in range(1, 1601):
        cid = f"CUST-{i:05d}"
        reg = rng.choices(REGIONS, weights=REGION_WEIGHTS, k=1)[0]
        city = rng.choice(CITIES[reg])
        seg = rng.choices(["Retail", "Prime", "Corporate"], weights=[0.58, 0.30, 0.12], k=1)[0]
        signup = date(2024, 3, 1) + timedelta(days=rng.randint(0, 620))
        customers.append(
            {
                "customer_id": cid,
                "region": reg,
                "city": city,
                "segment": seg,
                "signup_date": signup.isoformat(),
            }
        )
        cust_ids.append(cid)
        # Prime/Corporate customers order more frequently -> realistic repeat-customer rate
        w = 3.2 if seg == "Prime" else (2.4 if seg == "Corporate" else 1.0)
        cust_weights.append(w)
        cust_region[cid] = reg

    # 3. Orders & Shipments fact tables (Oct 2025 – Sep 2026)
    orders: list[dict[str, str]] = []
    shipments: list[dict[str, str]] = []

    month_sequence = [
        (2025, 10, 680), (2025, 11, 740), (2025, 12, 790),
        (2026, 1, 560),  (2026, 2, 540),  (2026, 3, 600),
        (2026, 4, 585),  (2026, 5, 620),  (2026, 6, 610),
        (2026, 7, 650),  (2026, 8, 675),  (2026, 9, 710),
    ]

    seq = 1
    for year, month, target_orders in month_sequence:
        dim = days_in_month(year, month)
        for _ in range(target_orders):
            oid = f"EC-{year}{seq:05d}"
            cid = rng.choices(cust_ids, weights=cust_weights, k=1)[0]
            reg = cust_region[cid]
            pid = rng.choice(list(prod_lookup.keys()))
            prod = prod_lookup[pid]

            order_dt = date(year, month, rng.randint(1, dim))
            qty = rng.choices([1, 2, 3, 4], weights=[0.66, 0.22, 0.08, 0.04], k=1)[0]
            discount_pct = rng.choices([0, 5, 10, 15, 20], weights=[0.46, 0.22, 0.18, 0.10, 0.04], k=1)[0]

            gross = round(prod["unit_price"] * qty, 2)
            discount_amt = round(gross * discount_pct / 100.0, 2)
            net = round(gross - discount_amt, 2)
            cost = round(prod["unit_cost"] * qty, 2)

            status = rng.choices(
                ["Delivered", "Returned", "Cancelled"],
                weights=[0.915, 0.048, 0.037],
                k=1,
            )[0]
            channel = rng.choices(CHANNELS, weights=[0.35, 0.42, 0.23], k=1)[0]
            payment = rng.choices(PAYMENTS, weights=[0.40, 0.22, 0.14, 0.10, 0.14], k=1)[0]

            orders.append(
                {
                    "order_id": oid,
                    "order_date": order_dt.isoformat(),
                    "customer_id": cid,
                    "product_id": pid,
                    "quantity": str(qty),
                    "gross_revenue": f"{gross:.2f}",
                    "discount_pct": str(discount_pct),
                    "discount_amount": f"{discount_amt:.2f}",
                    "net_revenue": f"{net:.2f}",
                    "cogs": f"{cost:.2f}",
                    "sales_channel": channel,
                    "payment_method": payment,
                    "order_status": status,
                }
            )

            # Create shipment row for non-cancelled orders
            if status != "Cancelled":
                carrier = rng.choices(CARRIERS, weights=[0.34, 0.28, 0.22, 0.16], k=1)[0]
                promised_days = rng.choice([3, 4, 5])
                promised_dt = order_dt + timedelta(days=promised_days)
                ship_dt = order_dt + timedelta(days=rng.choice([0, 1, 1, 2]))

                # Realistic carrier & regional delay probabilities
                base_delay_prob = 0.11
                if carrier == "Ecom Express":
                    base_delay_prob += 0.14
                elif carrier == "Shadowfax":
                    base_delay_prob += 0.08
                if reg == "East":
                    base_delay_prob += 0.11
                if month in (11, 12):
                    base_delay_prob += 0.07

                if rng.random() < base_delay_prob:
                    delay_days = rng.randint(1, 5)
                else:
                    delay_days = -rng.randint(0, 1)  # on time or 1 day early

                actual_dt = promised_dt + timedelta(days=delay_days)
                if actual_dt < ship_dt:
                    actual_dt = ship_dt

                shipments.append(
                    {
                        "shipment_id": f"SHP-{seq:06d}",
                        "order_id": oid,
                        "carrier": carrier,
                        "ship_date": ship_dt.isoformat(),
                        "promised_delivery_date": promised_dt.isoformat(),
                        "actual_delivery_date": actual_dt.isoformat(),
                        "delivery_status": "Delayed" if actual_dt > promised_dt else "On-Time",
                        "delay_days": str(max(0, (actual_dt - promised_dt).days)),
                    }
                )

            seq += 1

    # Save CSVs
    for fname, rows in [
        ("products.csv", products),
        ("customers.csv", customers),
        ("orders.csv", orders),
        ("shipments.csv", shipments),
    ]:
        path = BASE_DIR / fname
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"Generated {len(rows):,} rows -> {fname}")


if __name__ == "__main__":
    main()
