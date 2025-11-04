# user.py
from db import get_connection
from utils import hash_password, verify_password

def register_user():
    """Register a new user with hashed password."""
    conn = get_connection()
    cursor = conn.cursor()

    print("\n=== User Registration ===")
    username = input("Enter username: ").strip()
    password = input("Enter password: ").strip()

    if not username or not password:
        print("⚠ Username and password cannot be empty.")
        conn.close()
        return None

    # Hash password
    password_hash, salt = hash_password(password)

    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
            (username, password_hash, salt)
        )
        conn.commit()
        user_id = cursor.lastrowid
        print(f"✅ Registration successful! Your user id is {user_id}.")
        conn.close()
        return user_id
    except Exception as e:
        # Likely username already exists
        print("⚠ Username already exists or database error.")
        conn.close()
        return None

def login_user():
    """Authenticate user using hashed password. Returns user_id or None."""
    conn = get_connection()
    cursor = conn.cursor()

    print("\n=== User Login ===")
    username = input("Enter username: ").strip()
    password = input("Enter password: ").strip()

    if not username or not password:
        print("⚠ Enter both username and password.")
        conn.close()
        return None

    cursor.execute("SELECT id, password_hash, salt FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    if not row:
        print("⚠ Invalid username or password.")
        conn.close()
        return None

    user_id, stored_hash, stored_salt = row
    if verify_password(stored_hash, stored_salt, password):
        print("✅ Login successful!")
        conn.close()
        return user_id
    else:
        print("⚠ Invalid username or password.")
        conn.close()
        return None
# user.py
from db import get_connection
from utils import hash_password, verify_password

def register_user():
    """Register a new user with hashed password."""
    conn = get_connection()
    cursor = conn.cursor()

    print("\n=== User Registration ===")
    username = input("Enter username: ").strip()
    password = input("Enter password: ").strip()

    if not username or not password:
        print("⚠ Username and password cannot be empty.")
        conn.close()
        return None

    # Hash password
    password_hash, salt = hash_password(password)

    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
            (username, password_hash, salt)
        )
        conn.commit()
        user_id = cursor.lastrowid
        print(f"✅ Registration successful! Your user id is {user_id}.")
        conn.close()
        return user_id
    except Exception as e:
        # Likely username already exists
        print("⚠ Username already exists or database error.")
        conn.close()
        return None

def login_user():
    """Authenticate user using hashed password. Returns user_id or None."""
    conn = get_connection()
    cursor = conn.cursor()

    print("\n=== User Login ===")
    username = input("Enter username: ").strip()
    password = input("Enter password: ").strip()

    if not username or not password:
        print("⚠ Enter both username and password.")
        conn.close()
        return None

    cursor.execute("SELECT id, password_hash, salt FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    if not row:
        print("⚠ Invalid username or password.")
        conn.close()
        return None

    user_id, stored_hash, stored_salt = row
    if verify_password(stored_hash, stored_salt, password):
        print("✅ Login successful!")
        conn.close()
        return user_id
    else:
        print("⚠ Invalid username or password.")
        conn.close()
        return None
