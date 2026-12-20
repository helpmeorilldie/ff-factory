import threading, time, os, random
import registry, driver
from db import log

LOCK = threading.Lock()
STOP = threading.Event()

def kill(): return os.getenv("KILL", "0") == "1"
def cap(): return int(os.getenv("GLORY_CAP", 80))
def maxm(): return int(os.getenv("MAX_MATCHES", 20))

def _solo_pass():
    for a in registry.next_by_state("leveling", limit=1):
        r = driver.apply(a, driver.run_match(a))
        if r.banned:
            registry.retire(a["uid"], "ban during leveling")
        elif a["matches_today"] + 1 >= maxm():
            registry.mark(a["uid"], state="capped")
            log("info", f"{a['uid']} xp-capped at {a['level']}")

def _squad_pass():
    for row in registry.squads_ready():
        sid = row["squad_id"]
        members = registry.squad_members(sid)
        if len(members) != 4: continue
        log("info", f"squad {sid} match")
        for a in members:
            r = driver.apply(a, driver.run_match(a, squad_size=4))
            if r.banned:
                registry.retire(a["uid"], "ban in squad")
        for a in registry.squad_members(sid):
            if a["glory_today"] >= cap():
                registry.mark(a["uid"], state="capped")

def tick():
    if kill(): return
    if not LOCK.acquire(blocking=False): return
    try:
        registry.roll_day()
        registry.form_squads()
        _squad_pass() or _solo_pass()
        time.sleep(random.uniform(4, 11))   # human-ish gap between matches
    except Exception as e:
        log("error", f"scheduler: {e}")
    finally:
        LOCK.release()

def loop():
    log("info", "scheduler up")
    while not STOP.is_set():
        tick()
        STOP.wait(15)
