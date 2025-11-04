import sqlite3

def create_tables():
    conn = sqlite3.connect("finance_manager.db")
    cur = conn.cursor()

    # users table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        email TEXT
    );
    """)

    # transactions table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        type TEXT,
        category TEXT,
        amount REAL,
        date TEXT DEFAULT (DATE('now')),
        description TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)

    # budgets table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        category TEXT,
        amount REAL,
        month TEXT,
        year TEXT,
        UNIQUE(user_id, category, month, year)
    );
    """)

    # notifications table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        email TEXT,
        smtp_host TEXT,
        smtp_port INTEGER,
        smtp_user TEXT,
        smtp_pass TEXT,
        use_tls INTEGER
    );
    """)

    conn.commit()
    conn.close()
    print("✅ Database setup completed successfully!")

if __name__ == "__main__":
    create_tables()
