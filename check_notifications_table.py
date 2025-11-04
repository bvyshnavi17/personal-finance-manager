import sqlite3

conn = sqlite3.connect("finance_manager.db")
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
found = False
for name, in cur.fetchall():
    if name == "notifications":
        print("✅ notifications table found!")
        found = True
        break
if not found:
    print("⚠ notifications table missing!")
conn.close()
