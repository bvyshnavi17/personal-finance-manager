import csv
from db import get_connection
from datetime import datetime

def export_transactions_csv(user_id, filename=None, start_date=None, end_date=None):
    conn = get_connection()
    cursor = conn.cursor()
    sql = "SELECT id, type, category, amount, date, description FROM transactions WHERE user_id = ?"
    params = [user_id]
    if start_date and end_date:
        sql += " AND date BETWEEN ? AND ?"
        params.extend([start_date, end_date])
    sql += " ORDER BY date ASC"
    cursor.execute(sql, tuple(params))
    rows = cursor.fetchall()
    conn.close()

    if not filename:
        filename = f"transactions_{user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"

    with open(filename, "w", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["id", "type", "category", "amount", "date", "description"])
        writer.writerows(rows)
    print(f"✅ Transactions exported to {filename}")

def export_budgets_csv(user_id, filename=None, month=None, year=None):
    conn = get_connection()
    cursor = conn.cursor()
    sql = "SELECT id, category, amount, month, year FROM budgets WHERE user_id = ?"
    params = [user_id]
    if month and year:
        sql += " AND month = ? AND year = ?"
        params.extend([month, year])
    cursor.execute(sql, tuple(params))
    rows = cursor.fetchall()
    conn.close()

    if not filename:
        filename = f"budgets_{user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"

    with open(filename, "w", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["id", "category", "amount", "month", "year"])
        writer.writerows(rows)
    print(f"✅ Budgets exported to {filename}")
