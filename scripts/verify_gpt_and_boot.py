import subprocess, sys, time, os
import usb.core
import usb.backend.libusb1

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21"
ADB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/adb.exe"
FB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe"
LOADER = BASE + r"/work/loader-gpt-hook-hdrsize.img"
HEAD = BASE + r"/work/gpt_head_new.bin"
TAIL = BASE + r"/work/gpt_tail_new.bin"
LOG = BASE + r"/work/verify_gpt_and_boot.log"
BACKEND = usb.backend.libusb1.get_backend(
    find_library=lambda x: BASE + r"/baseline/ios-on-rmx3366-exp-v1/libusb-1.0.dll")


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {m}\n")


def run(args, timeout=600):
    r = subprocess.run(args, capture_output=True, timeout=timeout)
    out = ((r.stdout or b"") + (r.stderr or b"")).decode("utf-8", "replace").replace("\r", "").replace("\n", " | ").strip()
    return r.returncode, out


with open(LOG, "w", encoding="utf-8") as f:
    f.write(f"{time.strftime('%H:%M:%S')} verify_gpt_and_boot start\n")

checks = [
    ("dd if=/dev/block/sda of=/tmp/rb_head.bin bs=4096 skip=1 count=2",
     "/tmp/rb_head.bin", BASE + r"/work/rb_head.bin",
     open(HEAD, "rb").read()[4096:3*4096], "primary hdr+entries"),
    ("dd if=/dev/block/sda of=/tmp/rb_bent.bin bs=4096 skip=62056443 count=1",
     "/tmp/rb_bent.bin", BASE + r"/work/rb_bent.bin",
     open(TAIL, "rb").read()[59*4096:60*4096], "backup entries"),
    ("dd if=/dev/block/sda of=/tmp/rb_bhdr.bin bs=4096 skip=62056447 count=1",
     "/tmp/rb_bhdr.bin", BASE + r"/work/rb_bhdr.bin",
     open(TAIL, "rb").read()[63*4096:64*4096], "backup hdr"),
]
for cmd, remote, local, want, label in checks:
    rc, out = run([ADB, "shell", cmd], 90)
    assert rc == 0, (cmd, out)
    rc, out = run([ADB, "pull", remote, local], 90)
    assert rc == 0, (remote, out)
    got = open(local, "rb").read()
    ok = got == want
    log(f"verify {label}: {'OK' if ok else 'MISMATCH'} (got {len(got)} want {len(want)})")
    if not ok:
        diff = [(i, got[i], want[i]) for i in range(min(len(got), len(want))) if got[i] != want[i]]
        log(f"  first diffs: {diff[:8]}")
        sys.exit(1)

log("carved GPT verified on LUN0 (primary + backup)")
rc, out = run([ADB, "reboot", "bootloader"], 30)
log(f"adb reboot bootloader rc={rc} {out[-120:]!r}")

t0 = time.time()
while time.time() - t0 < 300:
    d = usb.core.find(idVendor=0x18D1, idProduct=0xD00D, backend=BACKEND)
    if d is not None:
        log(f"ABL D00D at bus {d.bus} addr {d.address}")
        break
    time.sleep(0.5)
else:
    log("timeout waiting ABL D00D"); sys.exit(1)

time.sleep(0.5)
for part in ("boot_a", "boot_b"):
    rc, out = run([FB, "flash", part, LOADER], 90)
    log(f"flash {part} rc={rc} {out[-220:]!r}")
    if rc != 0: sys.exit(1)
log("recovery intentionally left as OrangeFox")
rc, out = run([FB, "reboot"], 30)
log(f"reboot rc={rc} {out[-150:]!r}")
log("verify_gpt_and_boot done")
