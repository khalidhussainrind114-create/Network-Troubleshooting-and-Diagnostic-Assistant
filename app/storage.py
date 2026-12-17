import sqlite3
from app.config import DB_PATH

def initialize():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT, test_name TEXT, status TEXT,
            summary TEXT, target TEXT, details TEXT, duration_ms REAL, timestamp TEXT)""")

def save_result(r):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""INSERT INTO results(test_name,status,summary,target,details,duration_ms,timestamp)
        VALUES(?,?,?,?,?,?,?)""", (r.test_name,r.status,r.summary,r.target,r.details,r.duration_ms,r.timestamp))

def recent_results(limit=100):
    with sqlite3.connect(DB_PATH) as con:
        return con.execute("SELECT timestamp,test_name,status,target,summary FROM results ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
