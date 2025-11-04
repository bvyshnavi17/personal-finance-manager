# gui_main.py
"""
Tkinter GUI Prototype for Personal Finance Manager
- Robust login/register that adapts to your users table schema
- Add Income/Expense
- View / filter / delete transactions
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from db import get_connection

DB_DATE_FMT = "%Y-%m-%d"

# Try to import optional password helpers from utils (if present)
try:
    from utils import hash_password, verify_password
except Exception:
    hash_password = None
    verify_password = None

# ----------------- DB helper functions -----------------
def inspect_user_columns():
    """Return a list of column names for users table (or empty list)."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(users)")
        cols = [r[1] for r in cur.fetchall()]
        conn.close()
        return cols
    except Exception:
        try:
            conn.close()
        except:
            pass
        return []

def find_user(username, password):
    """
    Return user_id if credentials match (best-effort).
    - If 'password' column exists -> plain match username+password
    - If 'password_hash' + 'salt' exist and verify_password available -> verify hash
    - Else fallback: return user id by username only
    """
    username = username.strip()
    if not username:
        return None

    cols = inspect_user_columns()
    conn = get_connection()
    cur = conn.cursor()
    try:
        # Case A: plain password column exists
        if 'password' in cols:
            try:
                cur.execute("SELECT id FROM users WHERE username = ? AND password = ?", (username, password))
                row = cur.fetchone()
                if row:
                    return row[0]
            except Exception:
                pass  # fallthrough

        # Case B: hashed passwords exist and verify_password available
        if 'password_hash' in cols and 'salt' in cols and verify_password:
            try:
                cur.execute("SELECT id, password_hash, salt FROM users WHERE username = ?", (username,))
                row = cur.fetchone()
                if row:
                    uid, stored_hash, stored_salt = row
                    try:
                        if verify_password(password, stored_hash, stored_salt):
                            return uid
                    except Exception:
                        pass
            except Exception:
                pass  # fallthrough

        # Fallback: username-only
        try:
            cur.execute("SELECT id FROM users WHERE username = ?", (username,))
            row = cur.fetchone()
            if row:
                return row[0]
        except Exception:
            pass

        return None
    finally:
        try:
            conn.close()
        except:
            pass

def register_user_quick(username, password):
    """
    Create a user depending on schema.
    Returns (True, message) on success or (False, error_message).
    """
    username = username.strip()
    password = password or "demo123"
    if not username:
        return False, "Username required."

    cols = inspect_user_columns()
    conn = get_connection()
    cur = conn.cursor()
    try:
        if 'password' in cols:
            # plaintext column (demo only)
            cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            return True, f"User '{username}' created (plaintext password)."

        elif 'password_hash' in cols and 'salt' in cols and hash_password:
            ph, salt = hash_password(password)
            cur.execute("INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)", (username, ph, salt))
            conn.commit()
            return True, f"User '{username}' created (hashed password stored)."

        else:
            # fallback: try inserting username only
            try:
                cur.execute("INSERT INTO users (username) VALUES (?)", (username,))
                conn.commit()
                return True, f"User '{username}' created (username-only)."
            except Exception:
                # last fallback: attempt username + password into generic users table
                try:
                    cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
                    conn.commit()
                    return True, f"User '{username}' created (fallback plaintext)."
                except Exception as e:
                    return False, f"Registration failed: {e}"
    except Exception as e:
        return False, f"DB error while registering: {e}"
    finally:
        try:
            conn.close()
        except:
            pass

# ----------------- Transaction DB functions -----------------
def insert_transaction_db(user_id, ttype, category, amount, description):
    conn = get_connection()
    cur = conn.cursor()
    try:
        date = datetime.now().strftime(DB_DATE_FMT)
        cur.execute("""INSERT INTO transactions (user_id, type, category, amount, date, description)
                       VALUES (?, ?, ?, ?, ?, ?)""", (user_id, ttype, category, amount, date, description))
        conn.commit()
        return True
    except Exception as e:
        print("DB insert error:", e)
        return False
    finally:
        try:
            conn.close()
        except:
            pass

def fetch_transactions_db(user_id, start_date=None, end_date=None):
    conn = get_connection()
    cur = conn.cursor()
    try:
        sql = "SELECT id, type, category, amount, date, description FROM transactions WHERE user_id = ?"
        params = [user_id]
        if start_date and end_date:
            sql += " AND date BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        sql += " ORDER BY date DESC"
        cur.execute(sql, tuple(params))
        rows = cur.fetchall()
        return rows
    finally:
        try:
            conn.close()
        except:
            pass

# ----------------- Tkinter GUI -----------------
class FinanceGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Personal Finance Manager - GUI Prototype")
        self.geometry("1000x650")
        self.resizable(True, True)

        self.user_id = None

        # frames
        self.login_frame = LoginFrame(self, self.on_login_success)
        self.login_frame.pack(fill="both", expand=True)
        self.dashboard_frame = None

    def on_login_success(self, user_id, username):
        self.user_id = user_id
        self.login_frame.pack_forget()
        self.dashboard_frame = DashboardFrame(self, user_id, username, on_logout=self.on_logout)
        self.dashboard_frame.pack(fill="both", expand=True)

    def on_logout(self):
        if self.dashboard_frame:
            self.dashboard_frame.pack_forget()
            self.dashboard_frame.destroy()
            self.dashboard_frame = None
        self.user_id = None
        self.login_frame = LoginFrame(self, self.on_login_success)
        self.login_frame.pack(fill="both", expand=True)

class LoginFrame(ttk.Frame):
    def __init__(self, parent, login_callback):
        super().__init__(parent, padding=20)
        self.parent = parent
        self.login_callback = login_callback

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=2)

        ttk.Label(self, text="Personal Finance Manager", font=("Helvetica", 18)).grid(row=0, column=0, columnspan=2, pady=(0, 16))

        ttk.Label(self, text="Username:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.entry_user = ttk.Entry(self)
        self.entry_user.grid(row=1, column=1, sticky="we", padx=5, pady=5)

        ttk.Label(self, text="Password:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        self.entry_pass = ttk.Entry(self, show="*")
        self.entry_pass.grid(row=2, column=1, sticky="we", padx=5, pady=5)

        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=12)
        ttk.Button(btn_frame, text="Login", command=self.on_login).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="Register (quick)", command=self.on_register).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="Exit", command=parent.destroy).pack(side="left", padx=6)

    def on_login(self):
        username = self.entry_user.get().strip()
        password = self.entry_pass.get().strip()
        if not username:
            messagebox.showwarning("Input required", "Enter username")
            return
        user_id = find_user(username, password)
        if user_id:
            messagebox.showinfo("Login", f"Logged in as {username}")
            self.login_callback(user_id, username)
        else:
            messagebox.showerror("Login failed", "Invalid credentials or user not found.")

    def on_register(self):
        username = self.entry_user.get().strip()
        password = self.entry_pass.get().strip() or "demo123"
        if not username:
            messagebox.showwarning("Input required", "Enter username first")
            return
        ok, msg = register_user_quick(username, password)
        if ok:
            messagebox.showinfo("Registered", msg)
        else:
            messagebox.showerror("Register error", msg)

class DashboardFrame(ttk.Frame):
    def __init__(self, parent, user_id, username, on_logout):
        super().__init__(parent, padding=10)
        self.parent = parent
        self.user_id = user_id
        self.username = username
        self.on_logout = on_logout

        # Top header
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0,10))
        ttk.Label(header, text=f"Welcome, {username}", font=("Helvetica", 14)).pack(side="left")
        ttk.Button(header, text="Logout", command=self.logout).pack(side="right")

        # main paned window
        main = ttk.Panedwindow(self, orient="horizontal")
        main.pack(fill="both", expand=True)

        left = ttk.Frame(main, width=320)
        right = ttk.Frame(main)
        main.add(left, weight=1)
        main.add(right, weight=3)

        # Add transaction area
        ttk.Label(left, text="Add Transaction", font=("Helvetica", 12)).pack(pady=(0,8))
        form = ttk.Frame(left)
        form.pack(fill="x", padx=6)

        ttk.Label(form, text="Type:").grid(row=0, column=0, sticky="w")
        self.type_var = tk.StringVar(value="expense")
        type_combo = ttk.Combobox(form, textvariable=self.type_var, values=["income", "expense"], state="readonly")
        type_combo.grid(row=0, column=1, sticky="we", pady=4)

        ttk.Label(form, text="Category:").grid(row=1, column=0, sticky="w")
        self.cat_entry = ttk.Entry(form)
        self.cat_entry.grid(row=1, column=1, sticky="we", pady=4)

        ttk.Label(form, text="Amount:").grid(row=2, column=0, sticky="w")
        self.amount_entry = ttk.Entry(form)
        self.amount_entry.grid(row=2, column=1, sticky="we", pady=4)

        ttk.Label(form, text="Description:").grid(row=3, column=0, sticky="w")
        self.desc_entry = ttk.Entry(form)
        self.desc_entry.grid(row=3, column=1, sticky="we", pady=4)

        for i in range(2):
            form.columnconfigure(i, weight=1)

        ttk.Button(left, text="Add Transaction", command=self.add_transaction).pack(pady=8)
        ttk.Button(left, text="Open CLI Budget Menu", command=lambda: messagebox.showinfo("Note", "Budget features available in CLI main.py")).pack(pady=6)

        # Right: transactions view + filters
        top_right = ttk.Frame(right)
        top_right.pack(fill="x")
        ttk.Label(top_right, text="Transactions", font=("Helvetica", 12)).pack(side="left")

        filter_frame = ttk.Frame(top_right)
        filter_frame.pack(side="right")
        ttk.Label(filter_frame, text="Start (YYYY-MM-DD)").grid(row=0, column=0)
        self.start_entry = ttk.Entry(filter_frame, width=12)
        self.start_entry.grid(row=0, column=1, padx=4)
        ttk.Label(filter_frame, text="End (YYYY-MM-DD)").grid(row=0, column=2)
        self.end_entry = ttk.Entry(filter_frame, width=12)
        self.end_entry.grid(row=0, column=3, padx=4)
        ttk.Button(filter_frame, text="Apply", command=self.load_transactions).grid(row=0, column=4, padx=6)

        columns = ("id", "type", "category", "amount", "date", "description")
        self.tree = ttk.Treeview(right, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.tree.heading(col, text=col.capitalize())
            if col == "description":
                self.tree.column(col, width=240, anchor="w")
            elif col == "amount":
                self.tree.column(col, width=100, anchor="e")
            else:
                self.tree.column(col, width=120, anchor="w")
        self.tree.pack(fill="both", expand=True, pady=(8,0))

        bottom = ttk.Frame(right)
        bottom.pack(fill="x", pady=8)
        ttk.Button(bottom, text="Refresh", command=self.load_transactions).pack(side="left", padx=6)
        ttk.Button(bottom, text="Delete Selected", command=self.delete_selected).pack(side="left", padx=6)

        self.load_transactions()

    def add_transaction(self):
        ttype = self.type_var.get()
        category = self.cat_entry.get().strip()
        amount_text = self.amount_entry.get().strip()
        description = self.desc_entry.get().strip()
        if not category or not amount_text:
            messagebox.showwarning("Input required", "Enter category and amount")
            return
        try:
            amount = float(amount_text)
        except:
            messagebox.showerror("Invalid", "Amount must be a number")
            return

        ok = insert_transaction_db(self.user_id, ttype, category, amount, description)
        if ok:
            messagebox.showinfo("Added", f"{ttype.capitalize()} added")
            self.cat_entry.delete(0, "end")
            self.amount_entry.delete(0, "end")
            self.desc_entry.delete(0, "end")
            self.load_transactions()
        else:
            messagebox.showerror("DB error", "Failed to add transaction")

    def load_transactions(self):
        s = self.start_entry.get().strip()
        e = self.end_entry.get().strip()
        start = None
        end = None
        if s:
            try:
                datetime.strptime(s, DB_DATE_FMT)
                start = s
            except:
                messagebox.showerror("Invalid date", "Start date must be YYYY-MM-DD")
                return
        if e:
            try:
                datetime.strptime(e, DB_DATE_FMT)
                end = e
            except:
                messagebox.showerror("Invalid date", "End date must be YYYY-MM-DD")
                return

        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = fetch_transactions_db(self.user_id, start, end) if (start and end) else fetch_transactions_db(self.user_id)
        for r in rows:
            self.tree.insert("", "end", values=(r[0], r[1], r[2], f"{r[3]:.2f}", r[4], r[5]))

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select row", "Select a transaction to delete")
            return
        item = sel[0]
        vals = self.tree.item(item, "values")
        tx_id = vals[0]
        if messagebox.askyesno("Confirm", f"Delete transaction id {tx_id}?"):
            conn = get_connection()
            cur = conn.cursor()
            try:
                cur.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
                conn.commit()
                messagebox.showinfo("Deleted", "Transaction deleted")
                self.load_transactions()
            except Exception as e:
                messagebox.showerror("DB error", f"Could not delete: {e}")
            finally:
                try:
                    conn.close()
                except:
                    pass

    def logout(self):
        if messagebox.askyesno("Logout", "Do you want to logout?"):
            self.on_logout()

# ---------- Budget Management Window (Toplevel) ----------
class BudgetWindow(tk.Toplevel):
    """
    A small Toplevel window to set/check/update/delete monthly budgets.
    Reuses the same DB schema: budgets(user_id, category, amount, month, year)
    """
    def __init__(self, parent, user_id):
        super().__init__(parent)
        self.user_id = user_id
        self.title("Budget Management")
        self.geometry("700x450")
        self.transient(parent)
        self.grab_set()

        frm = ttk.Frame(self, padding=10)
        frm.pack(fill="both", expand=True)

        # Top: set budget form
        ttk.Label(frm, text="Set / Update Monthly Budget", font=("Helvetica", 12)).grid(row=0, column=0, columnspan=4, pady=(0,8))

        ttk.Label(frm, text="Category:").grid(row=1, column=0, sticky="e")
        self.b_cat = ttk.Entry(frm, width=20)
        self.b_cat.grid(row=1, column=1, sticky="w", padx=6)

        ttk.Label(frm, text="Amount (₹):").grid(row=1, column=2, sticky="e")
        self.b_amt = ttk.Entry(frm, width=12)
        self.b_amt.grid(row=1, column=3, sticky="w", padx=6)

        ttk.Label(frm, text="Month (MM):").grid(row=2, column=0, sticky="e")
        self.b_month = ttk.Entry(frm, width=6)
        self.b_month.grid(row=2, column=1, sticky="w", padx=6)

        ttk.Label(frm, text="Year (YYYY):").grid(row=2, column=2, sticky="e")
        self.b_year = ttk.Entry(frm, width=8)
        self.b_year.grid(row=2, column=3, sticky="w", padx=6)

        btn_frame = ttk.Frame(frm)
        btn_frame.grid(row=3, column=0, columnspan=4, pady=8)
        ttk.Button(btn_frame, text="Set / Update Budget", command=self.set_budget).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="Delete Budget", command=self.delete_budget).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="Refresh List", command=self.load_budgets).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="Close", command=self.destroy).pack(side="left", padx=6)

        # Separator
        sep = ttk.Separator(frm, orient="horizontal")
        sep.grid(row=4, column=0, columnspan=4, sticky="ew", pady=6)

        # Budgets list
        ttk.Label(frm, text="Budgets for selected month/year", font=("Helvetica", 11)).grid(row=5, column=0, columnspan=4, sticky="w")
        self.b_list_frame = ttk.Frame(frm)
        self.b_list_frame.grid(row=6, column=0, columnspan=4, sticky="nsew", pady=(6,0))
        frm.rowconfigure(6, weight=1)

        cols = ("id", "category", "amount", "month", "year")
        self.b_tree = ttk.Treeview(self.b_list_frame, columns=cols, show="headings", selectmode="browse", height=10)
        for c in cols:
            self.b_tree.heading(c, text=c.capitalize())
            if c == "amount":
                self.b_tree.column(c, width=100, anchor="e")
            else:
                self.b_tree.column(c, width=120, anchor="w")
        self.b_tree.pack(fill="both", expand=True, side="left")

        scrollbar = ttk.Scrollbar(self.b_list_frame, orient="vertical", command=self.b_tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.b_tree.configure(yscroll=scrollbar.set)

        # Status / hint
        self.status_lbl = ttk.Label(frm, text="", foreground="blue")
        self.status_lbl.grid(row=7, column=0, columnspan=4, sticky="w", pady=(8,0))

        # default month/year to current month
        now = datetime.now()
        self.b_month.insert(0, f"{now.month:02d}")
        self.b_year.insert(0, f"{now.year}")

        # initial load
        self.load_budgets()

    def set_status(self, text, color="blue"):
        self.status_lbl.config(text=text, foreground=color)

    def set_budget(self):
        cat = self.b_cat.get().strip()
        amt_text = self.b_amt.get().strip()
        month = self.b_month.get().strip()
        year = self.b_year.get().strip()
        if not cat or not amt_text or not month or not year:
            messagebox.showwarning("Input required", "Fill category, amount, month and year")
            return
        try:
            amt = float(amt_text)
        except:
            messagebox.showerror("Invalid", "Amount must be numeric")
            return

        # upsert logic
        conn = get_connection()
        cur = conn.cursor()
        try:
            # check if exists
            cur.execute("SELECT id FROM budgets WHERE user_id = ? AND category = ? AND month = ? AND year = ?",
                        (self.user_id, cat, month, year))
            row = cur.fetchone()
            if row:
                cur.execute("UPDATE budgets SET amount = ? WHERE id = ?", (amt, row[0]))
                self.set_status(f"Updated budget for {cat} ({month}/{year}) to ₹{amt:.2f}", "green")
            else:
                cur.execute("INSERT INTO budgets (user_id, category, amount, month, year) VALUES (?, ?, ?, ?, ?)",
                            (self.user_id, cat, amt, month, year))
                self.set_status(f"Set budget for {cat} ({month}/{year}) to ₹{amt:.2f}", "green")
            conn.commit()
        except Exception as e:
            messagebox.showerror("DB error", f"Could not set budget: {e}")
            self.set_status("DB error", "red")
        finally:
            try:
                conn.close()
            except:
                pass
        self.load_budgets()

    def delete_budget(self):
        # delete selected budget or by form values
        sel = self.b_tree.selection()
        if sel:
            item = sel[0]
            vals = self.b_tree.item(item, "values")
            bid = vals[0]
            if not messagebox.askyesno("Confirm", f"Delete budget id {bid}?"):
                return
            conn = get_connection()
            cur = conn.cursor()
            try:
                cur.execute("DELETE FROM budgets WHERE id = ?", (bid,))
                conn.commit()
                self.set_status("Budget deleted", "green")
            except Exception as e:
                messagebox.showerror("DB error", f"Could not delete: {e}")
                self.set_status("DB error", "red")
            finally:
                try:
                    conn.close()
                except:
                    pass
            self.load_budgets()
            return

        # else delete by form (category+month+year)
        cat = self.b_cat.get().strip()
        month = self.b_month.get().strip()
        year = self.b_year.get().strip()
        if not (cat and month and year):
            messagebox.showwarning("Input required", "Select a budget or enter category/month/year to delete")
            return
        if not messagebox.askyesno("Confirm", f"Delete budget for {cat} {month}/{year}?"):
            return
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("DELETE FROM budgets WHERE user_id = ? AND category = ? AND month = ? AND year = ?",
                        (self.user_id, cat, month, year))
            conn.commit()
            self.set_status("Budget deleted", "green")
        except Exception as e:
            messagebox.showerror("DB error", f"Could not delete: {e}")
            self.set_status("DB error", "red")
        finally:
            try:
                conn.close()
            except:
                pass
        self.load_budgets()

    def load_budgets(self):
        # Clear tree
        for r in self.b_tree.get_children():
            self.b_tree.delete(r)

        month = self.b_month.get().strip()
        year = self.b_year.get().strip()
        try:
            conn = get_connection()
            cur = conn.cursor()
            if month and year:
                cur.execute("SELECT id, category, amount, month, year FROM budgets WHERE user_id = ? AND month = ? AND year = ? ORDER BY category",
                            (self.user_id, month, year))
            else:
                cur.execute("SELECT id, category, amount, month, year FROM budgets WHERE user_id = ? ORDER BY year DESC, month DESC, category",
                            (self.user_id,))
            rows = cur.fetchall()
            for r in rows:
                self.b_tree.insert("", "end", values=(r[0], r[1], f"{r[2]:.2f}", r[3], r[4]))
            self.set_status(f"{len(rows)} budgets loaded", "blue")
        except Exception as e:
            messagebox.showerror("DB error", f"Could not load budgets: {e}")
            self.set_status("DB error", "red")
        finally:
            try:
                conn.close()
            except:
                pass


# ----------------- main -----------------
if __name__ == "__main__":
    app = FinanceGUI()
    app.mainloop()
