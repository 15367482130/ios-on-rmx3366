import subprocess, sys, time, os

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline"
FB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe"
IMG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/loader-partdxe.img"
LOG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/watch_partdxe2.log"
FL = os.path.join(BASE, "ios-on-rmx3366-exp-v1", "fb_libusb.py")
OUT = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/partdxe_s2_log.txt"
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
    f.write(f"{time.strftime('%H:%M:%S')} watch_partdxe2 start\n")

t0 = time.time()
seen = None
while time.time() - t0 < 1800:
    rc, out = run([FB, "devices"], timeout=8)
    if "a3036ff3" in out and "fastboot" in out:
        seen = out
        break
    time.sleep(2)

if not seen:
    log("timeout waiting for ABL fastboot")
    sys.exit(0)

log(f"ABL fastboot: {seen}")
time.sleep(2)
rc, out = run([FB, "flash", "recovery", IMG], timeout=60)
log(f"flash recovery: rc={rc} {out[-300:]!r}")
if rc != 0 or "Writing 'recovery'" not in out:
    log("flash failed; exit")
    sys.exit(1)
rc, out = run([FB, "reboot"], timeout=30)
log(f"reboot: rc={rc} {out[-200:]!r}")

# wait for xnuloader 4EE0
t1 = time.time()
up = False
while time.time() - t1 < 300:
    rc, out = run([PY, FL, "getvar", "product"], timeout=12, cwd=os.path.dirname(FL))
    if "xnuloader" in out:
        up = True
        break
    time.sleep(3)
log(f"xnuloader up: {up}; last={out[-160:]!r}")
if up:
    time.sleep(2)
    rc, out = run([PY, FL, "log", OUT], timeout=90, cwd=os.path.dirname(FL))
    log(f"capture log: rc={rc} {out[-300:]!r}")
    if os.path.exists(OUT):
        txt = open(OUT, encoding="utf-8", errors="replace").read()
        log("LOG_CONTENT_START")
        log(txt.strip())
        log("LOG_CONTENT_END")
log("watch_partdxe2 done")
