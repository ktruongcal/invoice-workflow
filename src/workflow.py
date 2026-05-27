"""
Invoice tracking & vendor management workflow.

Simulates the kind of AP workflow tracker built in Excel. Generates a realistic
invoice ledger for 50+ vendors with status, aging, and validation flags.

Outputs:
  - reports/invoice_ledger.csv   : full ledger of invoices with status
  - reports/aging_summary.csv    : aging buckets (current, 1-30, 31-60, 60+)
  - reports/vendor_summary.csv   : top vendors by outstanding balance
  - reports/validation_flags.csv : invoices caught by validation rules
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)


VENDORS = [
    "Acme Office Supplies", "Coastal Logistics", "Bayside Print Shop",
    "Northstar IT Services", "Granite Maintenance Co", "Pacific Couriers",
    "Summit Cleaning", "Western Telecom", "Aspen Catering",
    "Riverstone Legal", "Vertex Marketing", "Apex Consulting",
    "Cobalt Software", "Beacon Furniture", "Cascade Utilities",
    "Pinecrest Property Mgmt", "Sterling Hardware", "Maple Tree Staffing",
    "Pearl Insurance", "Quartz Analytics", "Redwood Storage",
    "Lakeshore HVAC", "Oakwood Materials", "Sierra Print Services",
    "Verdant Landscaping", "Highline Couriers", "Cobalt Compliance",
    "Bluepeak Travel", "Greystone Audit", "Talon Web Hosting",
    "Atlas Office Suites", "Brightline Electric", "Cardinal Equipment",
    "Driftwood Subscriptions", "Echo Technical Services", "Fjord Cleaning",
    "Glacier Office Snacks", "Hilltop Couriers", "Ironwood Furniture",
    "Junction Logistics", "Kestrel Software", "Larkspur Marketing",
    "Meridian Property", "Nautilus Hardware", "Onyx Telecom",
    "Patton Legal Group", "Quincy Office Supply", "Rosewood Catering",
    "Saltbox Storage", "Tidewater Insurance", "Umbra Print",
    "Vantage HR Services",
]

TODAY = date(2026, 3, 15)


def generate_ledger() -> list[dict]:
    """Generate 320 invoices across ~52 vendors with realistic aging."""
    rows = []
    inv_id = 10001

    for _ in range(320):
        vendor = random.choice(VENDORS)
        amount = round(random.lognormvariate(7.5, 0.9), 2)
        if amount > 50000:
            amount = round(random.uniform(2000, 25000), 2)

        # Issue date: spread across last 120 days
        days_ago = random.randint(0, 120)
        issue_date = TODAY - timedelta(days=days_ago)
        due_date = issue_date + timedelta(days=30)  # Net 30

        # Status logic: paid, scheduled, outstanding, overdue
        if days_ago > 60 and random.random() < 0.85:
            status = "Paid"
            paid_date = issue_date + timedelta(days=random.randint(15, 45))
        elif days_ago > 30 and random.random() < 0.55:
            status = "Paid"
            paid_date = issue_date + timedelta(days=random.randint(20, 40))
        elif due_date < TODAY:
            status = "Overdue"
            paid_date = ""
        elif due_date < TODAY + timedelta(days=7):
            status = "Scheduled"
            paid_date = ""
        else:
            status = "Outstanding"
            paid_date = ""

        rows.append({
            "invoice_id": f"INV-{inv_id:05d}",
            "vendor": vendor,
            "issue_date": issue_date.isoformat(),
            "due_date": due_date.isoformat(),
            "amount": amount,
            "status": status,
            "paid_date": paid_date,
        })
        inv_id += 1

    # Inject duplicate detection scenarios (will be flagged)
    # Two invoices with same vendor + same amount within 5 days = potential duplicate
    rows.append({
        "invoice_id": "INV-99001", "vendor": "Cobalt Software",
        "issue_date": "2026-02-20", "due_date": "2026-03-22",
        "amount": 4280.00, "status": "Outstanding", "paid_date": "",
    })
    rows.append({
        "invoice_id": "INV-99002", "vendor": "Cobalt Software",
        "issue_date": "2026-02-22", "due_date": "2026-03-24",
        "amount": 4280.00, "status": "Outstanding", "paid_date": "",
    })
    rows.append({
        "invoice_id": "INV-99003", "vendor": "Larkspur Marketing",
        "issue_date": "2026-02-10", "due_date": "2026-03-12",
        "amount": 8950.00, "status": "Overdue", "paid_date": "",
    })
    rows.append({
        "invoice_id": "INV-99004", "vendor": "Larkspur Marketing",
        "issue_date": "2026-02-12", "due_date": "2026-03-14",
        "amount": 8950.00, "status": "Overdue", "paid_date": "",
    })

    return rows


def compute_aging(ledger: list[dict]) -> list[dict]:
    """Aging buckets on unpaid invoices."""
    buckets = {"Current (not due)": 0, "1-30 days overdue": 0,
               "31-60 days overdue": 0, "60+ days overdue": 0}
    counts = dict.fromkeys(buckets.keys(), 0)

    for inv in ledger:
        if inv["status"] == "Paid":
            continue
        due = date.fromisoformat(inv["due_date"])
        days_overdue = (TODAY - due).days
        if days_overdue <= 0:
            b = "Current (not due)"
        elif days_overdue <= 30:
            b = "1-30 days overdue"
        elif days_overdue <= 60:
            b = "31-60 days overdue"
        else:
            b = "60+ days overdue"
        buckets[b] += inv["amount"]
        counts[b] += 1

    return [
        {"bucket": b, "outstanding_amount": round(amt, 2), "invoice_count": counts[b]}
        for b, amt in buckets.items()
    ]


def top_vendors(ledger: list[dict]) -> list[dict]:
    by_vendor: dict[str, dict] = {}
    for inv in ledger:
        v = inv["vendor"]
        if v not in by_vendor:
            by_vendor[v] = {"vendor": v, "outstanding": 0.0, "open_invoices": 0}
        if inv["status"] != "Paid":
            by_vendor[v]["outstanding"] += inv["amount"]
            by_vendor[v]["open_invoices"] += 1

    rows = sorted(by_vendor.values(), key=lambda r: r["outstanding"], reverse=True)
    return [{"vendor": r["vendor"],
             "outstanding": round(r["outstanding"], 2),
             "open_invoices": r["open_invoices"]} for r in rows[:10]]


def find_duplicates(ledger: list[dict]) -> list[dict]:
    """Flag potential duplicates: same vendor + same amount within 7 days."""
    flags = []
    by_key: dict = {}
    for inv in ledger:
        key = (inv["vendor"], inv["amount"])
        by_key.setdefault(key, []).append(inv)

    for (vendor, amount), invs in by_key.items():
        if len(invs) < 2:
            continue
        invs_sorted = sorted(invs, key=lambda i: i["issue_date"])
        for a, b in zip(invs_sorted, invs_sorted[1:]):
            d1 = date.fromisoformat(a["issue_date"])
            d2 = date.fromisoformat(b["issue_date"])
            if (d2 - d1).days <= 7:
                flags.append({
                    "flag_type": "Possible duplicate",
                    "invoice_a": a["invoice_id"],
                    "invoice_b": b["invoice_id"],
                    "vendor": vendor,
                    "amount": amount,
                    "days_apart": (d2 - d1).days,
                })
    return flags


def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    with open(REPORTS / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {name}  ({len(rows)} rows)")


def main() -> None:
    ledger = generate_ledger()
    write_csv("invoice_ledger.csv", ledger)
    write_csv("aging_summary.csv", compute_aging(ledger))
    write_csv("vendor_summary.csv", top_vendors(ledger))
    write_csv("validation_flags.csv", find_duplicates(ledger))

    paid = sum(1 for i in ledger if i["status"] == "Paid")
    print(f"\nLedger summary: {len(ledger)} invoices, {paid} paid, "
          f"{len(ledger) - paid} open across "
          f"{len({i['vendor'] for i in ledger})} vendors")


if __name__ == "__main__":
    main()
