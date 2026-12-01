import sqlite3
conn = sqlite3.connect("progress.db")
rows = conn.execute("SELECT * FROM progress").fetchall()
for row in rows:
    print(row)
conn.close()
