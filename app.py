import json
from pathlib import Path
from datetime import date, datetime
import argparse
from collections import defaultdict


DB_PATH = Path("expenses.json")

def load_data():
    if not DB_PATH.exists():
        return []
    with DB_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)

def save_data(items):
    with DB_PATH.open("w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)

def _validate_amount(amount):
    try:
        amt = round(float(amount), 2)
        if amt < 0:
            raise ValueError("Amount must be non-negative.")
        return amt
    except ValueError:
        raise ValueError("Amount must be a number (e.g., 12.50).")

def _validate_date_str(d):
    # Accepts YYYY-MM-DD
    try:
        datetime.strptime(d, "%Y-%m-%d")
        return d
    except Exception:
        raise ValueError("Date must be YYYY-MM-DD.")

def _validate_month_str(m):
    # Accepts YYYY-MM (for reports)
    try:
        datetime.strptime(m, "%Y-%m")
        return m
    except Exception:
        raise ValueError("Month must be YYYY-MM (e.g., 2025-08).")

def add_expense(amount, category, note, d=None):
    try:
        amount = _validate_amount(amount)
    except ValueError as e:
        print(f"Invalid amount: {e}")
        return

    if d is None:
        d = date.today().isoformat()
    else:
        try:
            d = _validate_date_str(d)
        except ValueError as e:
            print(f"Invalid date: {e}")
            return

    items = load_data()
    # simple monotonic id based on count
    eid = f"e_{len(items)+1:05d}"
    items.append({"id": eid, "amount": amount, "category": category, "note": note, "date": d})
    save_data(items)
    print(f"Added: {eid} £{amount:.2f} [{category}] {note} ({d})")

def list_expenses(limit=20):
    items = load_data()
    if not items:
        print("No expenses yet.")
        return
    for e in list(reversed(items))[:limit]:
        print(f"{e['id']} | £{e['amount']:.2f} | {e['category']:<12} | {e['date']} | {e['note']}")

def total(category=None):
    items = load_data()
    if category:
        items = [e for e in items if e["category"].lower() == category.lower()]
        print(f"Total for '{category}': £{sum(e['amount'] for e in items):.2f}")
    else:
        print(f"Total: £{sum(e['amount'] for e in items):.2f}")

def delete_expense(eid):
    items = load_data()
    new_items = [e for e in items if e["id"] != eid]
    if len(new_items) == len(items):
        print("Not found.")
    else:
        save_data(new_items)
        print("Deleted.")

# ---------- NEW: Monthly report by category ----------
def report_month(month_yyyy_mm):
    try:
        month = _validate_month_str(month_yyyy_mm)
    except ValueError as e:
        print(f"Invalid month: {e}")
        return

    items = load_data()
    month_items = [e for e in items if e["date"].startswith(month)]
    if not month_items:
        print(f"No expenses for {month}.")
        return

    by_cat = defaultdict(float)
    for e in month_items:
        by_cat[e["category"]] += float(e["amount"])
    month_total = sum(float(e["amount"]) for e in month_items)

    print(f"=== Report for {month} ===")
    print(f"Entries: {len(month_items)}")
    print("-" * 32)
    print(f"{'Category':<16} {'Total (£)':>12}")
    print("-" * 32)
    for cat in sorted(by_cat.keys(), key=str.lower):
        print(f"{cat:<16} {by_cat[cat]:>12.2f}")
    print("-" * 32)
    print(f"{'MONTH TOTAL':<16} {month_total:>12.2f}")

def build_parser():
    p = argparse.ArgumentParser(description="Expense Tracker (with monthly reports)")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="Add an expense")
    a.add_argument("amount")
    a.add_argument("category")
    a.add_argument("note")
    a.add_argument("--date", help="YYYY-MM-DD")
    a.set_defaults(func=lambda args: add_expense(args.amount, args.category, args.note, args.date))

    l = sub.add_parser("list", help="List recent expenses")
    l.add_argument("--limit", type=int, default=20)
    l.set_defaults(func=lambda args: list_expenses(args.limit))

    t = sub.add_parser("total", help="Show total spend")
    t.add_argument("--category")
    t.set_defaults(func=lambda args: total(args.category))

    d = sub.add_parser("delete", help="Delete by id")
    d.add_argument("id")
    d.set_defaults(func=lambda args: delete_expense(args.id))

    # NEW: report
    r = sub.add_parser("report", help="Monthly report by category")
    r.add_argument("--month", required=True, help="YYYY-MM (e.g., 2025-08)")
    r.set_defaults(func=lambda args: report_month(args.month))

    return p

def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
