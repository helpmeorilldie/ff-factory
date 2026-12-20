import time, cv2, numpy as np, uiautomator2 as u2, os

SER = os.getenv("ADB_SERIAL", "127.0.0.1:5555")
d = u2.connect(SER)

def _gray():
    return cv2.cvtColor(np.array(d.screenshot()), cv2.COLOR_RGB2GRAY)

def _find(shot, name, th=0.80):
    t = cv2.imread(f"templates/{name}", 0)
    if t is None: return None
    r = cv2.matchTemplate(shot, t, cv2.TM_CCOEFF_NORMED)
    _, mx, _, loc = cv2.minMaxLoc(r)
    if mx < th: return None
    h, w = t.shape
    return loc[0] + w // 2, loc[1] + h // 2

def _tap(x, y):
    d.click(int(x), int(y)); time.sleep(0.7)

def walk_tutorial():
    d.app_start(os.getenv("FF_PKG", "com.dts.freefiremax"))
    for _ in range(150):
        s = _gray()
        if _find(s, "hud_play.png"):
            return True
        for name in ("skip.png", "close.png", "ok.png"):
            p = _find(s, name, 0.75)
            if p: _tap(*p); break
        else:
            _tap(s.shape[1] * 0.5, s.shape[0] * 0.86)
        time.sleep(1.2)
    raise RuntimeError("tutorial stalled")

def play_match(seconds=95):
    for name in ("hud_play.png", "mode_br.png", "start.png"):
        for _ in range(20):
            p = _find(_gray(), name)
            if p: _tap(*p); break
            time.sleep(1)
    time.sleep(seconds)
    for _ in range(10):
        p = _find(_gray(), "leave.png")
        if p: _tap(*p); break
        time.sleep(1)
