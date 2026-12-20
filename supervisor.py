import time, os, subprocess, registry, driver
from db import log, q
import notifier

RESERVE = lambda: int(os.getenv("RESERVE_TARGET", 4))

def _dead_tokens():
    for a in q("SELECT * FROM accounts WHERE state IN ('in_guild','ready') AND token IS NULL"):
        if not driver.refresh_token(a):
            registry.retire(a["uid"], "jwt refresh failed", state="ready")

def _promote():
    ready = registry.next_by_state("ready")
    if ready and len(registry.q("SELECT uid FROM accounts WHERE state='in_guild'")) < 4:
        registry.mark(ready[0]["uid"], state="guild_pending")
        log("info", f"{ready[0]['uid']} queued for guild")

def _warn_reserve():
    n = registry.reserve()
    if n < RESERVE():
        notifier.send(f"reserve low: {n}/{RESERVE()}")

def loop():
    log("info", "supervisor up")
    while True:
        try:
            _dead_tokens()
            _promote()
            _warn_reserve()
        except Exception as e:
            log("error", f"supervisor: {e}")
        time.sleep(60)
