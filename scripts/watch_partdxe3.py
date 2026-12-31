import subprocess, sys, time, os

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline"
FB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe"
IMG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/loader-partdxe.img"
PAY = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/itn-persist.bin"
LOG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/watch_partdxe3.log"
FL = os.path.join(BASE, "ios-on-rmx3366-exp-v1", "fb_libusb.py")
FLDIR = os.path.dirname(FL)
PY = sys.executable


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")


def run(args, timeout=60, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        txt = ((r.stdout or "") + " " + (r.stderr or "")).replace("\r", "").replace("\n", " | ").strip()
        return r.returncode, txt
    except Exception as e:
        return 1, str(e)


with open(LOG, "w", encoding="utf-8") as f:
    f.write(f"{time.strftime('%H:%M:%S')} watch_partdxe3 start\n")

t0 = time.time()
while time.time() - t0 < 2400:
    rc, out = run([FB, "devices"], timeout=8)
    if "a3036ff3" in out and "fastboot" in out:
        break
    time.sleep(2)
else:
    log("timeout waiting for ABL fastboot")
    sys.exit(0)

log(f"ABL fastboot: {out}")
time.sleep(2)
rc, out = run([FB, "flash", "recovery", IMG], timeout=60)
log(f"flash recovery: rc={rc} {out[-220:]!r}")
if rc != 0 or "Writing 'recovery'" not in out:
    log("flash failed"); sys.exit(1)
run([FB, "reboot"], timeout=30)

# wait for xnuloader
t1 = time.time()
up = False
last = ""
while time.time() - t1 < 300:
    rc, last = run([PY, FL, "getvar", "product"], timeout=12, cwd=FLDIR)
    if "xnuloader" in last:
        up = True
        break
    time.sleep(3)
log(f"xnuloader up={up} last={last[-150:]!r}")
if not up:
    sys.exit(1)

# wait for UFS init / SUMMARY to complete, then ONE log read
time.sleep(18)
s1 = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/partdxe_s4_log.txt"
rc, out = run([PY, FL, "log", s1], timeout=90, cwd=FLDIR)
log(f"stage1 log rc={rc} {out[-200:]!r}")
txt = open(s1, encoding="utf-8", errors="replace").read() if os.path.exists(s1) else ""
log("S1_BEGIN\n" + txt.strip() + "\nS1_END")

if "darwin" not in txt.lower() or "no partition information" in txt.lower():
    log("DECISION: no darwin partition published; stop (need DXE debug)")
    sys.exit(0)

log("DECISION: darwin published -> flashing persistent iOS")
rc, out = run([PY, FL, "flash", IMG, "system.apfs", PAY], timeout=600, cwd=FLDIR)
log(f"flash iOS result rc={rc} {out[-400:]!r}")
if rc != 0:
    sys.exit(1)

# iOS running; wait 100 s then stop once to capture kernel log
time.sleep(100)
s2 = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/partdxe_ios_log.txt"
rc, out = run([PY, FL, "log", s2], timeout=120, cwd=FLDIR)
log(f"kernel log rc={rc} {out[-200:]!r}")
txt2 = open(s2, encoding="utf-8", errors="replace").read() if os.path.exists(s2) else ""
for line in txt2.splitlines():
    if any(k in line.lower() for k in ("ufs:", "var_store", "darwin", "writes", "panic")):
        log("K: " + line[:220])
log("watch_partdxe3 done")
