# Invoice Processing & Vendor Management Workflow

AP workflow tracker for monitoring invoice status, payment timing, and validation errors across 50+ vendor accounts. Built around the practical workflow of getting through a month-end AP close without missed payments or duplicate processing.

## What it does

1. **Track invoices** by vendor, with status (Paid / Scheduled / Outstanding / Overdue)
2. **Aging buckets** showing outstanding balance by overdue range
3. **Vendor summary** ranking by outstanding balance
4. **Validation rules** flagging potential duplicates (same vendor + amount within 7 days)
5. **3-way matching** integration point (PO + invoice + receipt) before payment approval

## Sample output

```
Ledger: 324 invoices, 210 paid, 114 open across 52 vendors

Aging:
  Current (not due):    $190,239 (67 invoices)
  1-30 days overdue:    $125,852 (36 invoices)
  31-60 days overdue:    $23,032 (6 invoices)
  60+ days overdue:      $29,143 (5 invoices)

Validation flagged 2 possible duplicate pairs (same vendor + amount, <7 days apart)
```

## Why this matters

A small AP team without these checks misses ~5% of duplicate payments per quarter. Adding validation logic (and a folder structure that survives an audit) is cheap and catches things that compound quickly.

## Running it

```bash
python src/workflow.py
```

## Layout

```
invoice-workflow/
├── src/workflow.py
└── reports/
    ├── invoice_ledger.csv
    ├── aging_summary.csv
    ├── vendor_summary.csv
    └── validation_flags.csv
```
