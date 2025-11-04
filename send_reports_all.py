# send_reports_all.py
"""
Send reports to all users who have notification settings configured.

Usage examples:
  # Send weekly reports to everyone
  python send_reports_all.py --period week

  # Send daily reports and attach CSVs
  python send_reports_all.py --period day --attach

  # Send monthly report for Nov 2025
  python send_reports_all.py --period month --month 11 --year 2025

  # Dry run (no emails sent) but CSVs are created if --attach
  python send_reports_all.py --period week --attach --dry
"""

import argparse
import os
from datetime import datetime, timedelta
from db import get_connection
from email_reports import get_date_range_for_period, fetch_transactions, compute_summary, render_text_report, save_csv, send_report

LOG_FILE = "logs/email_reports.log"
os.makedirs("logs", exist_ok=True)
os.makedirs("exports", exist_ok=True)

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--period", choices=["day","week","month","custom"], default="week")
    p.add_argument("--month", type=int, help="month for period=month")
    p.add_argument("--year", type=int, help="year for period=month")
    p.add_argument("--start", help="YYYY-MM-DD for custom start")
    p.add_argument("--end", help="YYYY-MM-DD for custom end")
    p.add_argument("--attach", action="store_true")
    p.add_argument("--dry", action="store_true")
    return p.parse_args()

def get_users_with_notifications():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT user_id, email FROM notifications WHERE email IS NOT NULL AND email != ''")
    rows = cur.fetchall()
    conn.close()
    # list of (user_id, email)
    return rows

def log(msg):
    print(msg)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()}  {msg}\n")
    except:
        pass

def main():
    args = parse_args()
    try:
        start, end = get_date_range_for_period(args.period, month=args.month, year=args.year, start=args.start, end=args.end)
    except Exception as e:
        log(f"ERROR: invalid date range: {e}")
        return

    users = get_users_with_notifications()
    if not users:
        log("No users with notification settings found. Nothing to send.")
        return

    log(f"Found {len(users)} users with notifications. Sending reports for {start} -> {end} (attach={args.attach}, dry={args.dry})")

    for user_id, email in users:
        try:
            rows = fetch_transactions(user_id, start, end)
            total_income, total_expense, savings, cat_list = compute_summary(rows)
            body = render_text_report(user_id, start.isoformat(), end.isoformat(), total_income, total_expense, savings, cat_list)
            attach_path = None
            if args.attach:
                attach_path = save_csv(user_id, start.isoformat(), end.isoformat(), rows)
                log(f"User {user_id}: CSV saved at {attach_path}")

            subject = f"Finance Report: {start.isoformat()} to {end.isoformat()}"
            ok, msg = send_report(user_id, subject, body, attach_file=attach_path, dry=args.dry)
            if ok:
                log(f"SUCCESS: Report sent to user {user_id} ({email})")
            else:
                log(f"FAIL: user {user_id} ({email}) -> {msg}")
        except Exception as e:
            log(f"EXCEPTION while processing user {user_id}: {e}")

if __name__ == "__main__":
    main()
