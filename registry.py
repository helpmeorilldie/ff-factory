import db, datetime as dt, os
from db import tx, q, one, log

def add(uid, password, region, device_id=None):
    with tx() as c:
        c.execute("""INSERT INTO accounts(uid,password,region,device_id,state)
                     VALUES(?,?,?,?,'registered')""",
                  (uid, password, region, device_id))
    log("info", f"registered {uid}")

def get(uid):
    return one("SELECT * FROM accounts WHERE uid=?", uid)

def mark(uid, **kw):
    if not kw: return
    cols = ",".join(f"{k}=?" for k in kw)
    with tx() as c:
        c.execute(f"UPDATE accounts SET {cols} WHERE uid=?", (*kw.values(), uid))

def next_by_state(state, limit=1):
    return q("""SELECT * FROM accounts
                WHERE state=? AND paused=0
                ORDER BY created_at LIMIT ?""", state, limit)

def bump(uid, matches=0, glory=0, xp=0):
    with tx() as c:
        c.execute("""UPDATE accounts SET matches_today=matches_today+?,
                     glory_today=glory_today+?, xp=xp+?,
                     last_match=datetime('now') WHERE uid=?""",
                  (matches, glory, xp, uid))

def roll_day():
    today = dt.date.today().isoformat()
    prev = one("SELECT v FROM settings WHERE k='day'")["v"]
    if prev == today: return False
    with tx() as c:
        c.execute("""INSERT INTO daily_cap(uid,day,matches,glory)
                     SELECT uid,?,matches_today,glory_today FROM accounts
                     WHERE matches_today>0 OR glory_today>0""", (prev,))
        c.execute("""UPDATE accounts SET matches_today=0, glory_today=0,
                     state=CASE WHEN state='capped' THEN
                       CASE WHEN level>=10 THEN 'in_guild' ELSE 'leveling' END
                     ELSE state END""")
        c.execute("UPDATE settings SET v=? WHERE k='day'", (today,))
    log("info", "day rolled")
    return True

def promote_ready(uid):
    """level>=10 -> ready -> guild queue"""
    a = get(uid)
    if a and a["level"] >= 10 and a["state"] in ("leveling","capped"):
        mark(uid, state="ready")
        log("info", f"{uid} reached 10")

def counts():
    return {r["state"]: r["n"] for r in
            q("SELECT state, count(*) n FROM accounts GROUP BY state")}

def reserve():
    return one("SELECT count(*) n FROM accounts WHERE state='ready' AND paused=0")["n"]

def form_squads():
    free = q("""SELECT uid FROM accounts WHERE state='in_guild' AND squad_id IS NULL
                AND paused=0 ORDER BY created_at""")
    made = 0
    while len(free) >= 4:
        batch, free = free[:4], free[4:]
        with tx() as c:
            sid = c.execute("INSERT INTO squad DEFAULT VALUES").lastrowid
            for r in batch:
                c.execute("UPDATE accounts SET squad_id=? WHERE uid=?", (sid, r["uid"]))
        made += 1
    return made

def squad_members(sid):
    return q("""SELECT * FROM accounts WHERE squad_id=? AND state='in_guild'
                AND paused=0 ORDER BY uid""", sid)

def squads_ready():
    return q("""SELECT squad_id FROM accounts WHERE state='in_guild' AND paused=0
                GROUP BY squad_id HAVING count(*)=4 AND max(glory_today)<?""",
             int(os.getenv("GLORY_CAP", 80)))

def retire(uid, reason, state="banned"):
    a = get(uid)
    with tx() as c:
        c.execute("""UPDATE accounts SET state=?, ban_reason=?, squad_id=NULL,
                     token=NULL WHERE uid=?""", (state, reason, uid))
    log("warn", f"{uid} -> {state}: {reason}")
    return a
