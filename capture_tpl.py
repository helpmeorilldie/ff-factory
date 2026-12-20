import uiautomator2 as u2, os, time
d = u2.connect(os.getenv("ADB_SERIAL","127.0.0.1:5555"))
os.makedirs("templates", exist_ok=True)
n = input("label: ")
d.screenshot(f"templates/{n}.png"); print("saved templates/%s.png" % n)
