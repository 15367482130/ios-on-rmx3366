import subprocess, sys, time, os

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline"
FL = os.path.join(BASE, "ios-on-rmx3366-exp-v1", "fb_libusb.py")
CWD = os.path.dirname(FL)
PY = sys.executable
IMG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/loader-gpt-hook-hdrsize.img"
PAY = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/itn-persist.bin"
LOG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/hook_verify.log"
KL = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/hook_ios_log.txt"


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")


def run(args, timeout=600):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=CWD)
        return r.returncode, ((r.stdout or "") + " " + (r.stderr or "")).replace("\r", "").replace("\n", " | ").strip()
    except Exception as e:
        return 1, str(e)


with open(LOG, "w", encoding="utf-8") as f:
    f.write(f"{time.strftime('%H:%M:%S')} verify_hook_now start\n")

rc, out = run([PY, FL, "flash", IMG, "../system.apfs", PAY], timeout=900)
log(f"flash rc={rc} {out[-500:]!r}")
if rc != 0: sys.exit(1)

time.sleep(95)
rc, out = run([PY, FL, "oem", "stop"], timeout=40)
log(f"oem stop rc={rc} {out[-200:]!r}")
time.sleep(5)
rc, out = run([PY, FL, "log", KL], timeout=120)
log(f"capture log rc={rc} {out[-200:]!r}")
txt = open(KL, encoding="utf-8", errors="replace").read() if os.path.exists(KL) else ""
log(f"kernel log chars={len(txt)}")
for line in txt.splitlines():
    if any(k in line.lower() for k in ("hkos", "ufs:", "var_store", "darwin", "writes", "panic", "halted")):
        log("K: " + line[:260])
log("verify done")
