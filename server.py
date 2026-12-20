import os, threading, json, secrets
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import db, registry, driver, factory, scheduler, supervisor
from db import q, log

TOKEN = os.getenv("PANEL_TOKEN", "dev")
app = FastAPI(title="ff-factory")

def auth(authorization: str = Header("")):
    if authorization.replace("Bearer ", "") != TOKEN:
        raise HTTPException(401, "bad token")

@app.on_event("startup")
def boot():
    db.init()
    threading.Thread(target=scheduler.loop, daemon=True).start()
    threading.Thread(target=supervisor.loop, daemon=True).start()
    threading.Thread(target=factory.loop, daemon=True).start()

@app.get("/", response_class=HTMLResponse)
def index(): return open("static/index.html").read()

@app.get("/api/state")
def state(authorization: str = Header("")):
    auth(authorization)
    return {
        "counts": registry.counts(),
        "reserve": registry.reserve(),
        "kill": os.getenv("KILL", "0") == "1",
        "factory": os.getenv("FACTORY_ENABLED", "0") == "1",
        "accounts": [dict(r) for r in q(
            """SELECT uid,state,level,glory_today,matches_today,squad_id,
                      paused,last_match,ban_reason FROM accounts
               ORDER BY CASE state WHEN 'in_guild' THEN 0 WHEN 'ready' THEN 1
               WHEN 'leveling' THEN 2 ELSE 3 END, created_at DESC LIMIT 200""")],
        "log": [dict(r) for r in q("SELECT at,level,msg FROM events ORDER BY id DESC LIMIT 60")],
    }

class Act(BaseModel):
    action: str

@app.post("/api/account/{uid}")
def act(uid: str, body: Act, authorization: str = Header("")):
    auth(authorization)
    a = registry.get(uid)
    if not a: raise HTTPException(404)
    m = {
        "pause":  {"paused": 1},
        "resume": {"paused": 0},
        "retire": {"state": "retired", "squad_id": None},
        "ban":    {"state": "banned", "ban_reason": "manual", "squad_id": None},
        "join":   {"state": "guild_pending"},
        "reset":  {"state": "leveling", "ban_reason": None},
    }[body.action]
    registry.mark(uid, **m)
    log("info", f"panel: {uid} {body.action}")
    return {"ok": True}

@app.post("/api/toggle/{what}")
def toggle(what: str, authorization: str = Header("")):
    auth(authorization)
    key = {"kill": "KILL", "factory": "FACTORY_ENABLED"}[what]
    os.environ[key] = "0" if os.getenv(key, "0") == "1" else "1"
    return {"ok": True, "value": os.environ[key]}

@app.post("/api/seed/{n}")
def seed(n: int, authorization: str = Header("")):
    auth(authorization)
    for i in range(n):
        uid = f"9{secrets.randbelow(10**9):09d}"
        registry.add(uid, "mockpass", os.getenv("REGION", "ind"))
        registry.mark(uid, state="leveling")
    return {"ok": True, "added": n}
