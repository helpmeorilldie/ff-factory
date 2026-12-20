import os, subprocess, time, random, json, uuid
import registry, driver
from db import log

ADB = ["adb", "-s", os.getenv("ADB_SERIAL", "127.0.0.1:5555")]
PKG = os.getenv("FF_PKG", "com.dts.freefiremax")
REGION = os.getenv("REGION", "ind")

def sh(*a, timeout=60):
    return subprocess.run(ADB + list(a), capture_output=True, text=True, timeout=timeout).stdout

def _fresh():
    sh("shell", "am", "force-stop", PKG)
    sh("shell", "pm", "clear", PKG)
    sh("shell", "settings", "put", "secure", "android_id", uuid.uuid4().hex[:16])

def _captures():
    raw = sh("shell", "su", "-c",
             f"cat /sdcard/Android/data/{PKG}/files/guest_accounts.json", timeout=20)
    try: return json.loads(raw or "[]")
    except Exception: return []

def create_one():
    """create -> tutorial -> 3 seed matches -> registry. Returns uid or None."""
    from tutorial import walk_tutorial, play_match
    _fresh()
    subprocess.Popen(["frida", "-U", "-n", "Gadget",
                      "-l", "dev/frida_injections/index.js",
                      "-l", "dev/frida_injections/capture_and_save_guest.js"])
    sh("shell", "monkey", "-p", PKG, "1")
    time.sleep(8)

    walk_tutorial()
    for _ in range(3):
        play_match()
    cap = _captures()[-1]
    if not cap.get("uid"):
        log("warn", "no capture"); return None

    registry.add(cap["uid"], cap["password"], REGION, cap.get("device_id"))
    for _ in range(3):
        a = registry.get(cap["uid"])
        driver.apply(a, driver.run_match(a))
    registry.mark(cap["uid"], state="leveling")
    log("info", f"factory produced {cap['uid']} @ lvl {registry.get(cap['uid'])['level']}")
    sh("shell", "su", "-c", "rm -f /data/local/tmp/tutorial_done")
    return cap["uid"]

def loop():
    while True:
        if os.getenv("FACTORY_ENABLED", "0") != "1" or os.getenv("KILL","0") == "1":
            time.sleep(20); continue
        if registry.reserve() >= int(os.getenv("RESERVE_TARGET", 4)):
            time.sleep(60); continue
        try:
            create_one()
        except Exception as e:
            log("error", f"factory: {e}")
        time.sleep(random.uniform(1800, 5400))   # stagger 30-90 min
