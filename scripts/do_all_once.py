"""One-shot: ABL fastboot -> OrangeFox -> write carved GPT into LUN0 -> ABL ->
flash loader into boot_a + boot_b + recovery -> reboot straight into loader.
"""
import subprocess, sys, time, os, hashlib
import usb.core
import usb.backend.libusb1

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21"
FB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe"
ADB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/adb.exe"
OFOX = BASE + r"/baseline/ofox/OFOX_OPPO_realme_SM8250_AC.img"
LOADER = BASE + r"/work/loader-gpt-hook-hdrsize.img"
HEAD = BASE + r"/work/gpt_head_new.bin"
TAIL = BASE + r"/work/gpt_tail_new.bin"
LOG = BASE + r"/work/do_all_once.log"
BACKEND = usb.backend.libusb1.get_backend(
    find_library=lambda x: BASE + r"/baseline/ios-on-rmx3366-exp-v1/libusb-1.0.dll")


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {m}\n")


def run(args, timeout=600):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return r.returncode, ((r.stdout or "") + " " + (r.stderr or "")).replace("\r", "").replace("\n", " | ").strip()
    except Exception as e:
        return 1, str(e)


def wait_d00d(limit=1800):
    t0 = time.time()
    while time.time() - t0 < limit:
        d = usb.core.find(idVendor=0x18D1, idProduct=0xD00D, backend=BACKEND)
        if d is not None:
            log(f"ABL D00D at bus {d.bus} addr {d.address}")
            return True
        time.sleep(0.5)
    log("timeout waiting ABL D00D")
    return False


def wait_recovery(limit=180):
    t0 = time.time()
    while time.time() - t0 < limit:
        rc, out = run([ADB, "devices"], timeout=10)
        if "recovery" in out:
            return True
        time.sleep(2)
    return False


with open(LOG, "w", encoding="utf-8") as f:
    f.write(f"{time.strftime('%H:%M:%S')} do_all_once start\n")

if not wait_d00d(): sys.exit(1)
time.sleep(0.5)
rc, out = run([FB, "flash", "recovery", OFOX], timeout=90)
log(f"flash OrangeFox rc={rc} {out[-200:]!r}")
if rc != 0: sys.exit(1)
rc, out = run([FB, "reboot", "recovery"], timeout=30)
log(f"reboot recovery rc={rc} {out[-150:]!r}")
if not wait_recovery():
    log("OrangeFox adb recovery not seen"); sys.exit(1)

# Verify LUN0 geometry before writing
rc, sz = run([ADB, "shell", "cat /sys/block/sda/size"], timeout=15)
log(f"sda size={sz!r}")
total = int(sz.strip().split()[-1])
assert total == 62056448, total
backup_ent_lba = total - 5      # 62056443
backup_hdr_lba = total - 1      # 62056447

for src in (HEAD, TAIL):
    rc, out = run([ADB, "push", src, "/tmp/" + os.path.basename(src)], timeout=60)
    log(f"push {os.path.basename(src)} rc={rc} {out[-120:]!r}")
    if rc != 0: sys.exit(1)

dds = [
    f"dd if=/tmp/gpt_head_new.bin of=/dev/block/sda bs=4096 seek=1 count=2 conv=notrunc,fsync",
    f"dd if=/tmp/gpt_tail_new.bin of=/dev/block/sda bs=4096 skip=59 seek={backup_ent_lba} count=1 conv=notrunc,fsync",
    f"dd if=/tmp/gpt_tail_new.bin of=/dev/block/sda bs=4096 skip=63 seek={backup_hdr_lba} count=1 conv=notrunc,fsync",
]
for cmd in dds:
    rc, out = run([ADB, "shell", cmd], timeout=90)
    log(f"{cmd} -> rc={rc} {out[-160:]!r}")
    if rc != 0: sys.exit(1)

# Read back and compare byte-for-byte
checks = [
    ("dd if=/dev/block/sda bs=4096 skip=1 count=2", HEAD[4096:3*4096], "primary hdr+entries"),
    (f"dd if=/dev/block/sda bs=4096 skip={backup_ent_lba} count=1", TAIL[59*4096:60*4096], "backup entries"),
    (f"dd if=/dev/block/sda bs=4096 skip={backup_hdr_lba} count=1", TAIL[63*4096:64*4096], "backup hdr"),
]
for cmd, want, label in checks:
    r = subprocess.run([ADB, "shell", cmd], capture_output=True, timeout=90)
    ok = r.returncode == 0 and r.stdout == want
    log(f"verify {label}: {'OK' if ok else 'MISMATCH'} (got {len(r.stdout)} want {len(want)})")
    if not ok: sys.exit(1)

log("carved GPT written and verified on LUN0")
run([ADB, "reboot", "bootloader"], timeout=30)
if not wait_d00d(): sys.exit(1)
time.sleep(0.5)
# Keep OrangeFox in recovery as the maintenance/root entry; loader lives in both boot slots.
for part in ("boot_a", "boot_b"):
    rc, out = run([FB, "flash", part, LOADER], timeout=90)
    log(f"flash {part} rc={rc} {out[-200:]!r}")
    if rc != 0: sys.exit(1)
log("recovery intentionally left as OrangeFox for future GPT maintenance")
rc, out = run([FB, "reboot"], timeout=30)
log(f"reboot rc={rc} {out[-150:]!r}")
log("do_all_once done")
