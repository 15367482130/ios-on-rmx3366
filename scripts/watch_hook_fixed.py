import subprocess, sys, time, os

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline"
FB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe"
IMG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/loader-gpt-hook-hdrsize.img"
PAY = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/itn-persist.bin"
LOG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/watch_hook_fixed.log"
KL = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/fixed_ios_log.txt"
FL = os.path.join(BASE, "ios-on-rmx3366-exp-v1", "fb_libusb.py")
FLDIR = os.path.dirname(FL)
PY = sys.executable


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {m}\n")


def run(args, timeout=600, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or "") + " " + (r.stderr or "")).replace("\r", "").replace("\n", " | ").strip()
    except Exception as e:
        return 1, str(e)


with open(LOG, "w", encoding="utf-8") as f:
    f.write(f"{time.strftime('%H:%M:%S')} watch_hook_fixed start\n")

t0 = time.time()
while time.time() - t0 < 2400:
    rc, out = run([FB, "devices"], timeout=8)
    if "a3036ff3" in out and "fastboot" in out and "xnuloader" not in out:
        break
    time.sleep(2)
else:
    log("timeout waiting for ABL fastboot"); sys.exit(0)

log("ABL fastboot found")
time.sleep(2)
rc, out = run([FB, "flash", "recovery", IMG], timeout=60)
log(f"flash recovery rc={rc} {out[-200:]!r}")
if rc != 0: sys.exit(1)
run([FB, "reboot"], timeout=30)

t1 = time.time()
up = False
last = ""
while time.time() - t1 < 120:
    rc, last = run([PY, FL, "getvar", "product"], timeout=12, cwd=FLDIR)
    if "xnuloader" in last:
        up = True; break
    time.sleep(3)
log(f"xnuloader up={up} last={last[-160:]!r}")
if not up: sys.exit(1)

rc, out = run([PY, FL, "flash", IMG, "../system.apfs", PAY], timeout=900, cwd=FLDIR)
log(f"flash iOS rc={rc} {out[-400:]!r}")
if rc != 0: sys.exit(1)

time.sleep(95)
rc, out = run([PY, FL, "oem", "stop"], timeout=40, cwd=FLDIR)
log(f"oem stop rc={rc} {out[-160:]!r}")
time.sleep(5)
rc, out = run([PY, FL, "log", KL], timeout=120, cwd=FLDIR)
log(f"capture log rc={rc} {out[-200:]!r}")
txt = open(KL, encoding="utf-8", errors="replace").read() if os.path.exists(KL) else ""
log(f"kernel log chars={len(txt)}")
for line in txt.splitlines():
    if any(k in line.lower() for k in ("hkos", "ufs:", "var_store", "darwin", "writes", "panic", "halted")):
        log("K: " + line[:260])
log("watch_hook_fixed done")
