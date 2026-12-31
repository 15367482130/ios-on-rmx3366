import subprocess, sys, time, os

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline"
FB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe"
IMG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/loader-sec-only.img"
LOG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/watch_sectest.log"
FL = os.path.join(BASE, "ios-on-rmx3366-exp-v1", "fb_libusb.py")
FLDIR = os.path.dirname(FL)
PY = sys.executable


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")


def run(args, timeout=60, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or "") + " " + (r.stderr or "")).replace("\r", "").replace("\n", " | ").strip()
    except Exception as e:
        return 1, str(e)


with open(LOG, "w", encoding="utf-8") as f:
    f.write(f"{time.strftime('%H:%M:%S')} watch_sectest start\n")

t0 = time.time()
while time.time() - t0 < 1800:
    rc, out = run([FB, "devices"], timeout=8)
    if "a3036ff3" in out and "fastboot" in out:
        break
    time.sleep(2)
else:
    log("timeout waiting for ABL fastboot"); sys.exit(0)

log("ABL fastboot found")
time.sleep(2)
rc, out = run([FB, "flash", "recovery", IMG], timeout=60)
log(f"flash rc={rc} {out[-180:]!r}")
if rc != 0: sys.exit(1)
run([FB, "reboot"], timeout=30)

t1 = time.time()
up = False
last = ""
while time.time() - t1 < 90:
    rc, last = run([PY, FL, "getvar", "product"], timeout=12, cwd=FLDIR)
    if "xnuloader" in last:
        up = True; break
    time.sleep(3)
log(f"SEC_ONLY loader up={up} last={last[-160:]!r}")
