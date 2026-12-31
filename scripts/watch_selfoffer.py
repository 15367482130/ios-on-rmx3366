import subprocess, sys, time, os
import usb.core
import usb.backend.libusb1

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline"
FB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe"
IMG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/loader-gpt-hook-hdrsize.img"
PAY = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/itn-native-nohc.bin"
LOG = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/watch_selfoffer.log"
KL = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/selfoffer_ios_log.txt"
FL = os.path.join(BASE, "ios-on-rmx3366-exp-v1", "fb_libusb.py")
FLDIR = os.path.dirname(FL)
PY = sys.executable
BACKEND = usb.backend.libusb1.get_backend(
    find_library=lambda x: os.path.join(FLDIR, "libusb-1.0.dll"))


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
    f.write(f"{time.strftime('%H:%M:%S')} watch_selfoffer start\n")

t0 = time.time()
while time.time() - t0 < 2400:
    d = usb.core.find(idVendor=0x18D1, idProduct=0xD00D, backend=BACKEND)
    if d is not None:
        log(f"ABL D00D seen at bus {d.bus} addr {d.address}")
        break
    time.sleep(0.5)
else:
    log("timeout waiting for ABL D00D"); sys.exit(0)

time.sleep(0.5)
rc, out = run([FB, "flash", "recovery", IMG], timeout=60)
log(f"flash recovery rc={rc} {out[-220:]!r}")
if rc != 0: sys.exit(1)
rc, out = run([FB, "reboot", "recovery"], timeout=30)
log(f"reboot recovery rc={rc} {out[-120:]!r}")

t1 = time.time()
up = False
last = ""
while time.time() - t1 < 150:
    rc, last = run([PY, FL, "getvar", "product"], timeout=12, cwd=FLDIR)
    if "xnuloader" in last:
        up = True
        break
    time.sleep(3)
log(f"xnuloader up={up} last={last[-160:]!r}")
if not up: sys.exit(1)

rc, out = run([PY, FL, "flash", IMG, "../system.apfs", PAY], timeout=900, cwd=FLDIR)
log(f"flash iOS rc={rc} {out[-380:]!r}")
if rc != 0: sys.exit(1)

time.sleep(60)
rc, out = run([PY, FL, "oem", "stop"], timeout=40, cwd=FLDIR)
log(f"oem stop rc={rc} {out[-160:]!r}")
time.sleep(5)
rc, out = run([PY, FL, "log", KL], timeout=120, cwd=FLDIR)
log(f"capture log rc={rc} {out[-180:]!r}")
txt = open(KL, encoding="utf-8", errors="replace").read() if os.path.exists(KL) else ""
log(f"kernel log chars={len(txt)}")
for line in txt.splitlines():
    lo = line.lower()
    if any(k in lo for k in ("ufs:", "native", "var_store", "var_save", "panic", "writes", "darwin", "xnu\ploader")):
        log("K: " + line[:280])
log("watch_selfoffer done")
