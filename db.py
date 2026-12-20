import sqlite3, os, contextlib, datetime as dt

DB = os.getenv("DB_PATH", "factory.db")

def conn():
    c = sqlite3.connect(DB, timeout=30, isolation_level=None, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA busy_timeout=30000")
    return c

@contextlib.contextmanager
def tx():
    c = conn()
    try:
        c.execute("BEGIN IMMEDIATE")
        yield c
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK")
        raise
    finally:
        c.close()

def q(sql, *a):
    c = conn()
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()

def one(sql, *a):
    c = conn()
    try:
        return c.execute(sql, a).fetchone()
    finally:
        c.close()

def log(level, msg):
    with tx() as c:
        c.execute("INSERT INTO events(level,msg) VALUES(?,?)", (level, msg))

def init():
    with conn() as c:
        c.executescript(open("schema.sql").read())
