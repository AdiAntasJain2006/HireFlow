# sqlite3 comes with Python and lets us use SQLite
import sqlite3

# ":memory:" makes a temporary database that vanishes at the end
conn = sqlite3.connect(":memory:")

# create a table: column name, data type, rules
conn.execute("""
    CREATE TABLE candidates (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT
    )
""")

# add rows; each ? is safely filled with a value
conn.execute("INSERT INTO candidates VALUES (?, ?, ?)", (1, "Asha", "asha@example.com"))
conn.execute("INSERT INTO candidates VALUES (?, ?, ?)", (2, "Rahul", None))

# read the rows back
for row in conn.execute("SELECT id, name, email FROM candidates ORDER BY id"):
    print(row)

conn.close()
