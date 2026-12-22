"""Generate two realistic, related datasets for reconciliation testing:
1. orders_erp.csv       - Internal ERP order ledger (Source A)
2. payments_gateway.csv - Payment gateway settlement export (Source B)

Intentionally injects controlled data-quality issues so the SQL & Python
reconciliation pipeline demonstrates detection of:
- Amount mismatches (rounding differences, partial refunds, fee deductions)
- Duplicate order/transaction records in both sources
- Missing/null mandatory fields (customer_id, order_date, amount, status)
- Unmatched ERP orders (missing from payment gateway)
- Orphan gateway settlements (missing from ERP)
- Currency mismatches & invalid status/negative amounts
- Settlement date anomalies (settled before order date)
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
BASE_DIR = Path(__file__).resolve().parent
START_DATE = date(2026, 7, 1)
END_DATE = date(2026, 9, 30)
NUM_BASE_ORDERS = 1200

REGIONS = ["South", "North", "West", "East"]
CHANNELS = ["Web", "Mobile App", "Marketplace"]
PAYMENT_METHODS = ["UPI", "Credit Card", "Debit Card", "Net Banking"]
ERP_STATUSES = ["Completed", "Completed", "Completed", "Completed", "Refunded", "Pending"]


def random_date(rng: random.Random, start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=rng.randint(0, delta))


def main() -> None:
    rng = random.Random(SEED)

    erp_rows: list[dict[str, str]] = []
    gw_rows: list[dict[str, str]] = []

    for i in range(1, NUM_BASE_ORDERS + 1):
        order_id = f"ORD-{2026}{i:05d}"
        customer_id = f"CUST-{rng.randint(1001, 1450)}"
        order_dt = random_date(rng, START_DATE, END_DATE)
        amount = round(rng.uniform(350.0, 14500.0), 2)
        currency = "INR"
        region = rng.choice(REGIONS)
        channel = rng.choice(CHANNELS)
        method = rng.choice(PAYMENT_METHODS)
        status = rng.choice(ERP_STATUSES)
        settlement_dt = order_dt + timedelta(days=rng.randint(0, 3))
        txn_id = f"TXN-{900000 + i}"

        erp_row = {
            "order_id": order_id,
            "customer_id": customer_id,
            "order_date": order_dt.isoformat(),
            "order_amount": f"{amount:.2f}",
            "currency": currency,
            "region": region,
            "sales_channel": channel,
            "order_status": status,
        }

        gw_row = {
            "transaction_id": txn_id,
            "order_id": order_id,
            "customer_id": customer_id,
            "settlement_date": settlement_dt.isoformat(),
            "settled_amount": f"{amount:.2f}",
            "currency": currency,
            "payment_method": method,
            "settlement_status": "Settled" if status != "Pending" else "Authorized",
            "gateway_fee": f"{round(amount * 0.018, 2):.2f}",
        }

        # Deterministic anomaly injection across non-overlapping buckets
        if i in range(15, 55):
            # Amount mismatch: minor fee deduction, partial capture, or keying error
            if i % 3 == 0:
                mismatch = round(amount - rng.uniform(50.0, 650.0), 2)
            elif i % 3 == 1:
                mismatch = round(amount * 0.982, 2)  # fee wrongly netted out
            else:
                mismatch = round(amount + rng.uniform(25.0, 300.0), 2)
            gw_row["settled_amount"] = f"{mismatch:.2f}"
            erp_rows.append(erp_row)
            gw_rows.append(gw_row)

        elif i in range(100, 118):
            # Missing in payment gateway (ERP order has no settlement record)
            erp_rows.append(erp_row)

        elif i in range(200, 214):
            # Currency mismatch
            gw_row["currency"] = "USD" if i % 2 == 0 else "GBP"
            erp_rows.append(erp_row)
            gw_rows.append(gw_row)

        elif i in range(300, 316):
            # Duplicate ERP order rows
            erp_rows.append(erp_row)
            dup_erp = dict(erp_row)
            if i % 2 == 0:
                dup_erp["order_date"] = (order_dt + timedelta(days=1)).isoformat()
            erp_rows.append(dup_erp)
            gw_rows.append(gw_row)

        elif i in range(400, 418):
            # Duplicate gateway settlement rows
            erp_rows.append(erp_row)
            gw_rows.append(gw_row)
            dup_gw = dict(gw_row)
            dup_gw["transaction_id"] = f"TXN-{950000 + i}"
            dup_gw["settlement_date"] = (settlement_dt + timedelta(days=1)).isoformat()
            gw_rows.append(dup_gw)

        elif i in range(500, 522):
            # Missing / null mandatory values in ERP
            choice = i % 4
            if choice == 0:
                erp_row["customer_id"] = ""
            elif choice == 1:
                erp_row["order_date"] = ""
            elif choice == 2:
                erp_row["order_amount"] = ""
            else:
                erp_row["order_status"] = ""
            erp_rows.append(erp_row)
            gw_rows.append(gw_row)

        elif i in range(600, 616):
            # Missing / null mandatory values in payment gateway
            choice = i % 3
            if choice == 0:
                gw_row["settled_amount"] = ""
            elif choice == 1:
                gw_row["settlement_date"] = ""
            else:
                gw_row["payment_method"] = ""
            erp_rows.append(erp_row)
            gw_rows.append(gw_row)

        elif i in range(700, 710):
            # Date anomaly: settled before order was placed
            gw_row["settlement_date"] = (order_dt - timedelta(days=rng.randint(1, 5))).isoformat()
            erp_rows.append(erp_row)
            gw_rows.append(gw_row)

        elif i in range(800, 809):
            # Status mismatch: ERP says Refunded/Pending while Gateway says Settled
            erp_row["order_status"] = "Cancelled" if i % 2 == 0 else "Refunded"
            gw_row["settlement_status"] = "Settled"
            erp_rows.append(erp_row)
            gw_rows.append(gw_row)

        else:
            erp_rows.append(erp_row)
            gw_rows.append(gw_row)

    # Inject orphan payment gateway records (no corresponding ERP order)
    for j in range(1, 16):
        orphan_dt = random_date(rng, START_DATE, END_DATE)
        orphan_amt = round(rng.uniform(499.0, 9800.0), 2)
        gw_rows.append(
            {
                "transaction_id": f"TXN-ORPH{j:04d}",
                "order_id": f"ORD-2026X{j:04d}",
                "customer_id": f"CUST-{rng.randint(1500, 1600)}",
                "settlement_date": orphan_dt.isoformat(),
                "settled_amount": f"{orphan_amt:.2f}",
                "currency": "INR",
                "payment_method": rng.choice(PAYMENT_METHODS),
                "settlement_status": "Settled",
                "gateway_fee": f"{round(orphan_amt * 0.018, 2):.2f}",
            }
        )

    # Shuffle slightly to mirror real operational exports
    rng.shuffle(erp_rows)
    rng.shuffle(gw_rows)

    erp_path = BASE_DIR / "orders_erp.csv"
    gw_path = BASE_DIR / "payments_gateway.csv"

    with erp_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(erp_rows[0].keys()))
        writer.writeheader()
        writer.writerows(erp_rows)

    with gw_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(gw_rows[0].keys()))
        writer.writeheader()
        writer.writerows(gw_rows)

    print(f"Generated {len(erp_rows)} ERP rows -> {erp_path.name}")
    print(f"Generated {len(gw_rows)} gateway rows -> {gw_path.name}")


if __name__ == "__main__":
    main()
