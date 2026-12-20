import os, httpx, time

_last = {}

def send(msg, key="default", gap=600):
    tok, chat = os.getenv("TG_TOKEN"), os.getenv("TG_CHAT")
    if not tok or not chat: return
    if time.time() - _last.get(key, 0) < gap: return
    _last[key] = time.time()
    try:
        httpx.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                   json={"chat_id": chat, "text": msg}, timeout=10)
    except Exception:
        pass
