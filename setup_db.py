import sqlite3

conn = sqlite3.connect("sap_dummy.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS SALES (
    order_id INTEGER,
    customer TEXT,
    country TEXT,
    amount REAL,
    date TEXT
)
""")

data = [
    (1, "Customer A", "Spain", 1000, "2025-01-10"),
    (2, "Customer B", "Germany", 2000, "2025-01-15"),
    (3, "Customer A", "Spain", 1500, "2025-02-01"),
    (4, "Customer C", "France", 3000, "2025-02-10"),
    (5, "Customer D", "Spain", 2500, "2025-03-05")
]

cursor.executemany("INSERT INTO SALES VALUES (?, ?, ?, ?, ?)", data)

conn.commit()
conn.close()

print("Dummy SAP DB created!")