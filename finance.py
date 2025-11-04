# finance.py
from db import get_connection
from tabulate import tabulate
from datetime import datetime
from utils import validate_amount, validate_date_iso, safe_text, input_amount
from budget import get_budget_limit_for_category
from notifications import get_notification_settings, send_email_notification

# ---------------- Add Transaction ----------------
def add_transaction(user_id, trans_type):
    """
    Add an income or expense transaction.
    - Validates inputs
    - Inserts into DB
    - If expense: checks budget and issues warnings/alerts (console + optional email)
    Returns True on success, False on failure.
    """
    trans_type = str(trans_type).lower()
    if trans_type not in ("income", "expense"):
        print("⚠ Invalid transaction type. Use 'income' or 'expense'.")
        return False

    category = safe_text(input("Enter category (e.g., Food, Salary, Rent): "))
    if not category:
        print("⚠ Category cannot be empty.")
        return False

    amount = input_amount("Enter amount: ")
    if amount is None:
        return False

    description = safe_text(input("Enter description (optional): ")) or ""
    date = datetime.now().strftime("%Y-%m-%d")

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO transactions (user_id, type, category, amount, date, description) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, trans_type, category, amount, date, description)
        )
        conn.commit()
    except Exception as e:
        print("❌ Database error while adding transaction:", e)
        return False

    # If expense, check budget, warn and optionally email
    if trans_type == "expense":
        try:
            month = datetime.now().strftime("%m")
            year = datetime.now().strftime("%Y")

            limit = get_budget_limit_for_category(user_id, category, month, year)
            if limit is not None:
                # total spent in this category for current month
                cursor.execute("""
                    SELECT SUM(amount) FROM transactions
                    WHERE user_id = ? AND type = 'expense' AND category = ? 
                      AND date BETWEEN ? AND ?
                """, (user_id, category, f"{year}-{month}-01", f"{year}-{month}-31"))
                total_spent = cursor.fetchone()[0] or 0

                percent = (total_spent / limit) * 100 if limit > 0 else 0

                # Console alerts
                if percent >= 100:
                    print(f"⚠ ALERT: Budget for '{category}' exceeded! Limit ₹{limit:.2f}, Spent ₹{total_spent:.2f} ({percent:.1f}%)")
                elif percent >= 80:
                    print(f"⚠ Warning: You've reached {percent:.1f}% of your budget for '{category}'. Limit ₹{limit:.2f}, Spent ₹{total_spent:.2f}")

                # Email notification if configured and threshold reached
                settings = get_notification_settings(user_id)
                if settings and percent >= 80:
                    subject = f"Budget Alert: {category} {int(percent)}% used"
                    body = (f"Hello,\n\nYour budget for '{category}' for {month}/{year} is ₹{limit:.2f}.\n"
                            f"You have spent ₹{total_spent:.2f} ({percent:.1f}%).\n\n"
                            "This is an automated alert from Personal Finance Manager.")
                    ok, msg = send_email_notification(user_id, subject, body)
                    if ok:
                        print("✉️ Email notification sent.")
                    else:
                        print("⚠ Failed to send email alert:", msg)

        except Exception as e:
            # Non-fatal: we already inserted the transaction; just notify in console
            print("⚠ Error while checking budget/notifications:", e)
    # close DB connection
    try:
        conn.close()
    except:
        pass

    print(f"✅ {trans_type.capitalize()} added successfully!")
    return True


# ---------------- View Transactions ----------------
def view_transactions(user_id, start_date=None, end_date=None, sort_by="date", desc=False):
    """
    Display all transactions for a user (optionally between start_date and end_date).
    start_date/end_date must be 'YYYY-MM-DD' or None.
    """
    if start_date and not validate_date_iso(start_date):
        print("⚠ Invalid start date format. Use YYYY-MM-DD.")
        return
    if end_date and not validate_date_iso(end_date):
        print("⚠ Invalid end date format. Use YYYY-MM-DD.")
        return

    allowed_sort = ("date", "amount", "category", "type")
    if sort_by not in allowed_sort:
        sort_by = "date"
    order = "DESC" if desc else "ASC"

    sql = "SELECT id, type, category, amount, date, description FROM transactions WHERE user_id = ?"
    params = [user_id]
    if start_date and end_date:
        sql += " AND date BETWEEN ? AND ?"
        params.extend([start_date, end_date])

    sql += f" ORDER BY {sort_by} {order}"

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall()
    except Exception as e:
        print("❌ Error reading transactions:", e)
        return
    finally:
        try:
            conn.close()
        except:
            pass

    if not rows:
        print("⚠ No transactions found.")
        return

    headers = ["ID", "Type", "Category", "Amount", "Date", "Description"]
    print(tabulate(rows, headers=headers, tablefmt="grid"))


# ---------------- Filter Transactions ----------------
def filter_transactions(user_id):
    """
    Interactive filter: type / category / date range.
    """
    print("\n=== Filter Transactions ===")
    print("1. Filter by Type (income/expense)")
    print("2. Filter by Category")
    print("3. Filter by Date Range")
    choice = input("Enter your choice (1/2/3): ").strip()

    base_sql = "SELECT id, type, category, amount, date, description FROM transactions WHERE user_id = ?"
    params = [user_id]

    if choice == '1':
        t = safe_text(input("Enter type (income/expense): ")).lower()
        if t not in ("income", "expense"):
            print("⚠ Invalid type.")
            return
        base_sql += " AND type = ?"
        params.append(t)

    elif choice == '2':
        cat = safe_text(input("Enter category name: "))
        if not cat:
            print("⚠ Invalid category.")
            return
        base_sql += " AND category = ?"
        params.append(cat)

    elif choice == '3':
        sd = safe_text(input("Start date (YYYY-MM-DD): "))
        ed = safe_text(input("End date (YYYY-MM-DD): "))
        sd_v = validate_date_iso(sd)
        ed_v = validate_date_iso(ed)
        if not (sd_v and ed_v):
            print("⚠ Invalid date(s). Use YYYY-MM-DD.")
            return
        base_sql += " AND date BETWEEN ? AND ?"
        params.extend([sd_v, ed_v])

    else:
        print("⚠ Invalid choice.")
        return

    sort_by = input("Sort by (date/amount/category/type) [date]: ").strip() or "date"
    desc = input("Descending? (y/N): ").strip().lower() == 'y'
    if sort_by not in ("date", "amount", "category", "type"):
        sort_by = "date"

    final_sql = f"{base_sql} ORDER BY {sort_by} {'DESC' if desc else 'ASC'}"

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(final_sql, tuple(params))
        rows = cursor.fetchall()
    except Exception as e:
        print("❌ Error querying filtered transactions:", e)
        return
    finally:
        try:
            conn.close()
        except:
            pass

    if not rows:
        print("⚠ No matching transactions found.")
        return

    headers = ["ID", "Type", "Category", "Amount", "Date", "Description"]
    print(tabulate(rows, headers=headers, tablefmt="grid"))


# ---------------- Calculate totals ----------------
def calculate_totals(user_id, start_date=None, end_date=None):
    """
    Calculate total income, total expenses, and savings for optional date range.
    Returns (total_income, total_expense, savings)
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()

        if start_date and end_date:
            if not (validate_date_iso(start_date) and validate_date_iso(end_date)):
                raise ValueError("Invalid date format for totals.")
            cursor.execute("""
                SELECT SUM(CASE WHEN type='income' THEN amount ELSE 0 END),
                       SUM(CASE WHEN type='expense' THEN amount ELSE 0 END)
                FROM transactions
                WHERE user_id = ? AND date BETWEEN ? AND ?
            """, (user_id, start_date, end_date))
        else:
            cursor.execute("""
                SELECT SUM(CASE WHEN type='income' THEN amount ELSE 0 END),
                       SUM(CASE WHEN type='expense' THEN amount ELSE 0 END)
                FROM transactions
                WHERE user_id = ?
            """, (user_id,))

        row = cursor.fetchone() or (0, 0)
        total_income = row[0] or 0
        total_expense = row[1] or 0
        savings = total_income - total_expense
        return total_income, total_expense, savings
    except Exception as e:
        print("❌ Error calculating totals:", e)
        return 0, 0, 0
    finally:
        try:
            conn.close()
        except:
            pass
