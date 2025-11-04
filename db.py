import sqlite3
import os

DB_FILENAME = "finance_manager.db"

def get_connection():
    conn = sqlite3.connect(DB_FILENAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def initialize_db():
    """Create necessary tables if they don't exist (idempotent)."""
    conn = get_connection()
    cursor = conn.cursor()

    # Users table with password_hash and salt
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL
    );
    ''')

    # Transactions table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        type TEXT NOT NULL CHECK(type IN ('income','expense')),
        category TEXT,
        amount REAL,
        date TEXT,
        description TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')
    
        # Notifications table (store per-user SMTP & recipient settings)
    cursor.execute('''CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        email TEXT,
        smtp_host TEXT,
        smtp_port INTEGER,
        smtp_user TEXT,
        smtp_pass TEXT,
        use_tls INTEGER DEFAULT 1,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')


    # Budgets table - unique constraint across user/category/month/year to prevent duplicates
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        month TEXT NOT NULL,
        year TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        UNIQUE(user_id, category, month, year)
    );
    ''')


    # Indexes
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions(user_id, date);')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_budgets_user_month_year ON budgets(user_id, month, year);')

    conn.commit()
    conn.close()

if __name__ == "__main__":
    initialize_db()
    print("✅ Database initialized/updated successfully.")
