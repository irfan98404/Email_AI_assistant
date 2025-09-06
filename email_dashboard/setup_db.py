import sqlite3

conn = sqlite3.connect("emails.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender TEXT,
    subject TEXT,
    date TEXT,
    sentiment TEXT,
    priority TEXT,
    response TEXT
    body TEXT
)
""")

conn.commit()
conn.close()

print("Database and table created successfully!")
