import os, json, random, subprocess, datetime as dt, httpx
import registry
from db import log

REGION   = os.getenv("REGION", "ind")
BACKEND  = os.getenv("BACKEND", "mock")
BOT_REPO = os.getenv("BOT_REPO", "./bot")
MATCH_CMD= os.getenv("BOT_MATCH_CMD", "")
JWT_CMD  = os.getenv("JWT_CMD", "")

LXP = [0,0,100,150,220,300,400,520,660,820,1000,1200,1500]

def level_for(xp):
    lv = 1
    for i, t in enumerate(LXP):
        if xp >= t: lv = i
    return min(lv, len(LXP) - 1)

class Result:
    __slots__ = ("xp","glory","alive","banned","err")
    def __init__(self, xp=0, glory=0, alive=True, banned=False, err=None):
        self.xp, self.glory, self.alive, self.banned, self.err = xp, glory, alive, banned, err

def refresh_token(acct):
    if BACKEND == "mock":
        registry.mark(acct["uid"], token="mock", token_at=dt.datetime.utcnow().isoformat())
        return "mock"
    if not JWT_CMD: return acct["token"]
    out = subprocess.run(JWT_CMD.format(repo=BOT_REPO, uid=acct["uid"], pw=acct["password"]),
                         shell=True, capture_output=True, text=True, timeout=60)
    tok = out.stdout.strip().splitlines()[-1] if out.returncode == 0 else None
    if tok:
        registry.mark(acct["uid"], token=tok, token_at=dt.datetime.utcnow().isoformat())
    return tok

def run_match(acct, squad_size=1):
    if BACKEND == "mock":
        return _mock(acct, squad_size)
    cmd = MATCH_CMD.format(repo=BOT_REPO, uid=acct["uid"], pw=acct["password"], region=acct["region"])
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return Result(err="timeout")
    if p.returncode != 0:
        return Result(err=(p.stderr or "exit")[-300:])
    try:
        d = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return Result(err="unparsable output")
    return Result(d.get("xp",0), d.get("glory",0), d.get("alive",True),
                  d.get("banned",False), d.get("err"))

def _mock(acct, squad_size):
    if random.random() < 0.004:
        return Result(banned=True)
    alive = random.random() < 0.35
    xp = random.randint(70, 140) if alive else random.randint(30, 70)
    glory = 4 if squad_size >= 2 else 0
    if random.random() < 0.02:
        return Result(err="transient")
    return Result(xp=xp, glory=glory, alive=alive)

def apply(acct, res):
    uid = acct["uid"]
    if res.err: return res
    xp = (acct["xp"] or 0) + res.xp
    registry.bump(uid, matches=1, glory=res.glory, xp=res.xp)
    registry.mark(uid, level=level_for(xp))
    registry.promote_ready(uid)
    return res
