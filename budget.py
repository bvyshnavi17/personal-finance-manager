# budget.py
from db import get_connection
from tabulate import tabulate
from utils import validate_month, validate_year, safe_text, input_amount
from notifications import get_notification_settings, send_email_notification

# ---------------- Set Budget ----------------
def set_budget(user_id):
    category = safe_text(input("Enter category name: "))
    if not category:
        print("⚠ Category required.")
        return

    amount = input_amount("Enter budget amount (₹): ")
    if amount is None:
        return

    month_raw = input("Enter month (MM): ").strip()
    month = validate_month(month_raw)
    year_raw = input("Enter year (YYYY): ").strip()
    year = validate_year(year_raw)
    if not (month and year):
        print("⚠ Invalid month/year.")
        return

    try:
        conn = get_connection()
        cursor = conn.cursor()
        # Note: budgets table columns: user_id, category, amount, month, year
        # Use a simple upsert: if row exists update, else insert
        cursor.execute("""
            SELECT id FROM budgets
            WHERE user_id = ? AND category = ? AND month = ? AND year = ?
        """, (user_id, category, month, year))
        row = cursor.fetchone()
        if row:
            cursor.execute("""
                UPDATE budgets SET amount = ? WHERE id = ?
            """, (amount, row[0]))
        else:
            cursor.execute("""
                INSERT INTO budgets (user_id, category, amount, month, year)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, category, amount, month, year))
        conn.commit()
        print(f"✅ Budget set: {category} → ₹{amount:.2f} for {month}/{year}")
    except Exception as e:
        print("❌ DB error setting budget:", e)
    finally:
        try:
            conn.close()
        except:
            pass


# ---------------- Check Budget Status ----------------
def check_budget_status(user_id):
    month = input("Enter month (MM): ").strip()
    year = input("Enter year (YYYY): ").strip()
    month_v = validate_month(month)
    year_v = validate_year(year)
    if not (month_v and year_v):
        print("⚠ Invalid month/year.")
        return

    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT category, amount FROM budgets
            WHERE user_id = ? AND month = ? AND year = ?
        """, (user_id, month_v, year_v))
        budgets = cur.fetchall()
        if not budgets:
            print("⚠ No budgets for that period.")
            return

        report = []
        for category, limit in budgets:
            # total spent for that category in that month/year
            cur.execute("""
                SELECT SUM(amount) FROM transactions
                WHERE user_id = ? AND type = 'expense' AND category = ? AND strftime('%m', date) = ? AND strftime('%Y', date) = ?
            """, (user_id, category, month_v, year_v))
            total_spent = cur.fetchone()[0] or 0
            remaining = limit - total_spent
            status = "✅ Within Budget" if remaining >= 0 else "⚠ Exceeded!"
            report.append([category, f"₹{limit:.2f}", f"₹{total_spent:.2f}", f"₹{remaining:.2f}", status])

            # If exceeded or near threshold, attempt to send email alert (if configured)
            try:
                percent = (total_spent / limit) * 100 if limit > 0 else 0
                # send if exceeded or >=80%
                if percent >= 80:
                    settings = get_notification_settings(user_id)
                    if settings:
                        subject = f"Budget Alert: {category} — {int(percent)}% used"
                        body = (f"Hello,\n\nYour budget for '{category}' for {month_v}/{year_v} is ₹{limit:.2f}.\n"
                                f"You have spent ₹{total_spent:.2f} ({percent:.1f}%).\n\n"
                                "This is an automated alert from Personal Finance Manager.")
                        ok, msg = send_email_notification(user_id, subject, body)
                        if ok:
                            print(f"✉️ Email notification sent for category '{category}'.")
                        else:
                            print(f"⚠ Failed to send email for '{category}': {msg}")
                    else:
                        # no notification settings configured — just print local alert
                        if percent >= 100:
                            print(f"⚠ Budget exceeded for '{category}' — no email configured. Spent ₹{total_spent:.2f} / Limit ₹{limit:.2f}")
                        else:
                            print(f"⚠ Nearing budget for '{category}' — {percent:.1f}% used (no email configured).")
            except Exception as e:
                # don't break the loop for mailing issues
                print("⚠ Notification error (non-fatal):", e)

    except Exception as e:
        print("❌ DB error:", e)
        return
    finally:
        try:
            conn.close()
        except:
            pass

    headers = ["Category", "Budget Limit", "Spent", "Remaining", "Status"]
    print(tabulate(report, headers=headers, tablefmt="grid"))


# ---------------- Update Budget ----------------
def update_budget(user_id):
    month_raw = input("Enter month (MM): ").strip()
    month = validate_month(month_raw)
    year_raw = input("Enter year (YYYY): ").strip()
    year = validate_year(year_raw)
    category = safe_text(input("Enter category to update: "))
    if not (month and year and category):
        print("⚠ Invalid input.")
        return

    new_amt = input_amount("Enter new budget amount: ")
    if new_amt is None:
        return

    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE budgets SET amount = ? WHERE user_id = ? AND category = ? AND month = ? AND year = ?",
                    (new_amt, user_id, category, month, year))
        if cur.rowcount == 0:
            print("⚠ No matching budget found.")
        else:
            conn.commit()
            print("✅ Budget updated.")
    except Exception as e:
        print("❌ DB error:", e)
    finally:
        try:
            conn.close()
        except:
            pass


# ---------------- Delete Budget ----------------
def delete_budget(user_id):
    month_raw = input("Enter month (MM): ").strip()
    month = validate_month(month_raw)
    year_raw = input("Enter year (YYYY): ").strip()
    year = validate_year(year_raw)
    category = safe_text(input("Enter category to delete: "))
    if not (month and year and category):
        print("⚠ Invalid input.")
        return

    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM budgets WHERE user_id = ? AND category = ? AND month = ? AND year = ?",
                    (user_id, category, month, year))
        if cur.rowcount == 0:
            print("⚠ No matching budget found.")
        else:
            conn.commit()
            print("🗑 Budget deleted.")
    except Exception as e:
        print("❌ DB error:", e)
    finally:
        try:
            conn.close()
        except:
            pass


# ---------------- Helper: get budget limit for a category ----------------
def get_budget_limit_for_category(user_id, category, month, year):
    """
    Returns the set budget limit (amount) or None if not set.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT amount FROM budgets
            WHERE user_id = ? AND category = ? AND month = ? AND year = ?
        """, (user_id, category, month, year))
        row = cursor.fetchone()
        return row[0] if row else None
    except Exception as e:
        print("❌ Error fetching budget limit:", e)
        return None
    finally:
        try:
            conn.close()
        except:
            pass
