import hashlib
import os
from datetime import datetime

# --- Password helpers (keep your current scheme) ---
def hash_password(password):
    salt = os.urandom(16)
    hash_obj = hashlib.sha256(salt + password.encode())
    password_hash = hash_obj.hexdigest()
    return password_hash, salt.hex()

def verify_password(stored_hash, stored_salt, provided_password):
    hash_obj = hashlib.sha256(bytes.fromhex(stored_salt) + provided_password.encode())
    return hash_obj.hexdigest() == stored_hash

# --- Validators ---
def validate_amount(value):
    """Return float > 0 or None if invalid."""
    try:
        a = float(value)
        if a > 0:
            return a
    except Exception:
        pass
    return None

def validate_month(month):
    """Return 'MM' string or None."""
    try:
        m = int(month)
        if 1 <= m <= 12:
            return f"{m:02d}"
    except Exception:
        pass
    return None

def validate_year(year):
    """Return 'YYYY' string or None."""
    s = str(year).strip()
    if len(s) == 4 and s.isdigit():
        return s
    return None

def validate_date_iso(date_str):
    """Validate YYYY-MM-DD and return same string or None."""
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        return d.strftime("%Y-%m-%d")
    except Exception:
        return None

def safe_text(s):
    """Trim and return text or None if empty."""
    if s is None:
        return None
    t = str(s).strip()
    return t if t != "" else None

# --- Input helpers for CLI ---
def input_amount(prompt="Enter amount: "):
    val = input(prompt).strip()
    amt = validate_amount(val)
    if amt is None:
        print("⚠ Invalid amount. Enter a positive number.")
    return amt

def input_month_year():
    month_raw = input("Enter month (1-12 or 01-12): ").strip()
    month = validate_month(month_raw)
    year_raw = input("Enter year (YYYY): ").strip()
    year = validate_year(year_raw)
    if month is None or year is None:
        print("⚠ Invalid month or year.")
        return None, None
    return month, year
