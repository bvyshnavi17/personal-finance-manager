# report.py
from db import get_connection
from tabulate import tabulate

def _normalize_month(month):
    """Return 'MM' string for month (accepts int or str)."""
    if month is None:
        return None
    m = str(month).strip()
    try:
        mi = int(m)
        if 1 <= mi <= 12:
            return f"{mi:02d}"
    except Exception:
        pass
    # if already '01'..'12'
    if len(m) == 2 and m.isdigit() and 1 <= int(m) <= 12:
        return m
    return None

def _normalize_year(year):
    y = str(year).strip()
    if len(y) == 4 and y.isdigit():
        return y
    return None

def monthly_report(user_id, month, year):
    """Generate a detailed monthly income & expense report."""
    mm = _normalize_month(month)
    yy = _normalize_year(year)
    if mm is None or yy is None:
        print("⚠ Invalid month or year. Month should be 1-12, year should be YYYY.")
        return

    conn = get_connection()
    cursor = conn.cursor()

    print(f"\n=== Monthly Report for {int(mm)}/{yy} ===")

    # Totals by type
    cursor.execute("""
        SELECT type, SUM(amount)
        FROM transactions
        WHERE user_id = ? AND strftime('%m', date) = ? AND strftime('%Y', date) = ?
        GROUP BY type
    """, (user_id, mm, yy))

    totals = dict(cursor.fetchall() or [])
    income = totals.get("income", 0) or 0
    expense = totals.get("expense", 0) or 0
    balance = income - expense

    print("\nSummary:")
    print(f"Total Income : ₹{income:.2f}")
    print(f"Total Expense: ₹{expense:.2f}")
    print(f"Net Balance  : ₹{balance:.2f}")

    # Category-wise expense breakdown
    cursor.execute("""
        SELECT category, SUM(amount)
        FROM transactions
        WHERE user_id = ? AND type = 'expense'
          AND strftime('%m', date) = ? AND strftime('%Y', date) = ?
        GROUP BY category
        ORDER BY SUM(amount) DESC
    """, (user_id, mm, yy))
    categories = cursor.fetchall()

    if categories:
        print("\nCategory-wise Expenses:")
        print(tabulate(categories, headers=["Category", "Amount (₹)"], tablefmt="grid"))
    else:
        print("\nNo expenses recorded for this month.")

    conn.close()


def yearly_report(user_id, year):
    """Generate yearly report."""
    yy = _normalize_year(year)
    if yy is None:
        print("⚠ Invalid year. Use YYYY format.")
        return

    conn = get_connection()
    cursor = conn.cursor()

    print(f"\n=== Yearly Report for {yy} ===")

    cursor.execute("""
        SELECT type, SUM(amount)
        FROM transactions
        WHERE user_id = ? AND strftime('%Y', date) = ?
        GROUP BY type
    """, (user_id, yy))
    totals = dict(cursor.fetchall() or [])
    income = totals.get("income", 0) or 0
    expense = totals.get("expense", 0) or 0
    balance = income - expense

    print("\nSummary:")
    print(f"Total Income : ₹{income:.2f}")
    print(f"Total Expense: ₹{expense:.2f}")
    print(f"Net Balance  : ₹{balance:.2f}")

    # Optionally show monthly breakdown (income/expense per month)
    cursor.execute("""
        SELECT strftime('%m', date) AS month,
               SUM(CASE WHEN type='income' THEN amount ELSE 0 END) AS income,
               SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) AS expense
        FROM transactions
        WHERE user_id = ? AND strftime('%Y', date) = ?
        GROUP BY month
        ORDER BY month
    """, (user_id, yy))
    rows = cursor.fetchall()
    if rows:
        print("\nMonthly breakdown (MM | Income | Expense):")
        # convert month numbers to int for clearer printing
        rows_pretty = [(int(m), inc or 0, exp or 0) for (m, inc, exp) in rows]
        print(tabulate(rows_pretty, headers=["Month", "Income (₹)", "Expense (₹)"], tablefmt="grid"))
    else:
        print("\nNo transactions found for this year.")

    conn.close()
