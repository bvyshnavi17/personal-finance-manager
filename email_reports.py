# email_reports.py
"""
Email Reports for Personal Finance Manager

Usage (examples):
    # Send today's summary
    python email_reports.py --user 1 --period day

    # Send last 7 days summary (weekly)
    python email_reports.py --user 1 --period week

    # Send monthly summary for Nov 2025
    python email_reports.py --user 1 --period month --month 11 --year 2025

    # Custom range (YYYY-MM-DD)
    python email_reports.py --user 1 --start 2025-11-01 --end 2025-11-30

Notes:
- Requires your notifications settings to be configured for that user (option 15).
- Saves CSV to ./exports/ and attaches it (if --attach).
- Uses send_email_notification(user_id, subject, body) defined in notifications.py
"""

import os
import csv
import argparse
from datetime import datetime, timedelta
from db import get_connection
from notifications import get_notification_settings, send_email_notification
# inside email_reports.py replace send_report(...) implementation with:
from notifications import get_notification_settings, send_email_with_attachment, send_email_notification

EXPORT_DIR = "exports"
os.makedirs(EXPORT_DIR, exist_ok=True)

def parse_args():
    p = argparse.ArgumentParser(description="Send finance email reports for a user")
    p.add_argument("--user", type=int, required=True, help="user_id")
    p.add_argument("--period", choices=["day", "week", "month", "custom"], default="day")
    p.add_argument("--month", type=int, help="month number (1-12) for period=month")
    p.add_argument("--year", type=int, help="year (YYYY) for period=month")
    p.add_argument("--start", help="start date YYYY-MM-DD for custom range")
    p.add_argument("--end", help="end date YYYY-MM-DD for custom range")
    p.add_argument("--attach", action="store_true", help="Attach CSV of transactions")
    p.add_argument("--dry", action="store_true", help="Print report but do not send email")
    return p.parse_args()

def get_date_range_for_period(period, month=None, year=None, start=None, end=None):
    today = datetime.now().date()
    if period == "day":
        s = e = today
    elif period == "week":
        e = today
        s = e - timedelta(days=6)  # last 7 days including today
    elif period == "month":
        if not (month and year):
            # default to current month
            month = today.month
            year = today.year
        s = datetime(year, month, 1).date()
        # next month first day - 1 day
        if month == 12:
            next_month = datetime(year + 1, 1, 1).date()
        else:
            next_month = datetime(year, month + 1, 1).date()
        e = next_month - timedelta(days=1)
    elif period == "custom":
        if not (start and end):
            raise ValueError("For custom period provide --start and --end (YYYY-MM-DD)")
        s = datetime.strptime(start, "%Y-%m-%d").date()
        e = datetime.strptime(end, "%Y-%m-%d").date()
    else:
        s = e = today
    return s, e

def fetch_transactions(user_id, start_date, end_date):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, type, category, amount, date, description
        FROM transactions
        WHERE user_id = ? AND date BETWEEN ? AND ?
        ORDER BY date ASC
    """, (user_id, start_date.isoformat(), end_date.isoformat()))
    rows = cur.fetchall()
    conn.close()
    return rows

def compute_summary(trans_rows):
    total_income = sum(r[3] for r in trans_rows if r[1] == "income")
    total_expense = sum(r[3] for r in trans_rows if r[1] == "expense")
    savings = total_income - total_expense
    # category-wise expenses
    cat_exp = {}
    for r in trans_rows:
        if r[1] == "expense":
            cat = r[2] or "Uncategorized"
            cat_exp[cat] = cat_exp.get(cat, 0) + (r[3] or 0)
    # sort categories by amount desc
    cat_list = sorted(cat_exp.items(), key=lambda x: x[1], reverse=True)
    return total_income, total_expense, savings, cat_list

def render_text_report(user_id, start_date, end_date, total_income, total_expense, savings, cat_list):
    header = f"Personal Finance Manager — Report for user {user_id}\nPeriod: {start_date} to {end_date}\n\n"
    lines = [header]
    lines.append(f"Total Income : ₹{total_income:.2f}")
    lines.append(f"Total Expense: ₹{total_expense:.2f}")
    lines.append(f"Savings      : ₹{savings:.2f}\n")
    lines.append("Category-wise Expenses:")
    if cat_list:
        for cat, amt in cat_list:
            lines.append(f" - {cat}: ₹{amt:.2f}")
    else:
        lines.append(" - No expenses recorded")
    return "\n".join(lines)

def save_csv(user_id, start_date, end_date, rows):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{EXPORT_DIR}/transactions_user{user_id}_{start_date}_{end_date}_{ts}.csv"
    with open(filename, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "type", "category", "amount", "date", "description"])
        for r in rows:
            w.writerow(r)
    return filename

def send_report(user_id, subject, body, attach_file=None, dry=False):
    settings = get_notification_settings(user_id)
    if not settings:
        return False, "No notification settings configured for this user."

    if dry:
        print("DRY RUN - not sending.")
        return True, "dry-run"

    if attach_file:
        ok, msg = send_email_with_attachment(user_id, subject, body, attach_file)
    else:
        ok, msg = send_email_notification(user_id, subject, body)
    return ok, msg


def main():
    args = parse_args()
    try:
        start, end = get_date_range_for_period(args.period, month=args.month, year=args.year, start=args.start, end=args.end)
    except Exception as e:
        print("Error parsing date range:", e)
        return

    rows = fetch_transactions(args.user, start, end)
    total_income, total_expense, savings, cat_list = compute_summary(rows)
    report_text = render_text_report(args.user, start.isoformat(), end.isoformat(), total_income, total_expense, savings, cat_list)

    attach_path = None
    if args.attach:
        attach_path = save_csv(args.user, start.isoformat(), end.isoformat(), rows)
        print("CSV saved to:", attach_path)

    subject = f"Finance Report: {start.isoformat()} to {end.isoformat()}"

    # Print report locally
    print("\n" + report_text + "\n")

    if args.dry:
        print("Dry run - not sending email.")
        return

    ok, msg = send_report(args.user, subject, report_text, attach_file=attach_path, dry=args.dry)
    if ok:
        print("✅ Report sent successfully.")
    else:
        print("❌ Failed to send report:", msg)

if __name__ == "__main__":
    main()
