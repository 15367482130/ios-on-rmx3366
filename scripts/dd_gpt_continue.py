"""Continue from OrangeFox recovery: write carved GPT into LUN0, verify,
reboot to ABL, flash loader into boot_a + boot_b (keep OrangeFox in recovery).
"""
import subprocess, sys, time, os
import usb.core
import usb.backend.libusb1

BASE = r"C:/Users/79908/WorkBuddy/2026-12-29-11-11-21"
FB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe"
ADB = r"C:/Users/79908/Desktop/fastboot工具/platform-tools/adb.exe"
LOADER = BASE + r"/work/loader-gpt-hook-hdrsize.img"
HEAD = BASE + r"/work/gpt_head_new.bin"
TAIL = BASE + r"/work/gpt_tail_new.bin"
LOG = BASE + r"/work/dd_gpt_continue.log"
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


def sh(cmd, timeout=90):
    return subprocess.run([ADB, "shell", cmd], capture_output=True, timeout=timeout)


def wait_d00d(limit=600):
    t0 = time.time()
    while time.time() - t0 < limit:
        d = usb.core.find(idVendor=0x18D1, idProduct=0xD00D, backend=BACKEND)
        if d is not None:
            log(f"ABL D00D at bus {d.bus} addr {d.address}")
            return True
        time.sleep(0.5)
    log("timeout waiting ABL D00D")
    return False


with open(LOG, "w", encoding="utf-8") as f:
    f.write(f"{time.strftime('%H:%M:%S')} dd_gpt_continue start\n")

rc, out = run([ADB, "devices"], timeout=10)
assert "recovery" in out, out
r = sh("cat /sys/block/sda/size", 15)
total512 = int(r.stdout.decode().strip())
assert total512 == 496451584, total512
total4k = total512 // 8
assert total4k == 62056448
log(f"sda size: {total512} x512B = {total4k} x4096B")
backup_ent_lba = total4k - 5      # 62056443
backup_hdr_lba = total4k - 1      # 62056447

for src in (HEAD, TAIL):
    rc, out = run([ADB, "push", src, "/tmp/" + os.path.basename(src)], timeout=60)
    log(f"push {os.path.basename(src)} rc={rc} {out[-120:]!r}")
    if rc != 0: sys.exit(1)

dds = [
    f"dd if=/tmp/gpt_head_new.bin of=/dev/block/sda bs=4096 skip=1 seek=1 count=2 conv=notrunc,fsync",
    f"dd if=/tmp/gpt_tail_new.bin of=/dev/block/sda bs=4096 skip=59 seek={backup_ent_lba} count=1 conv=notrunc,fsync",
    f"dd if=/tmp/gpt_tail_new.bin of=/dev/block/sda bs=4096 skip=63 seek={backup_hdr_lba} count=1 conv=notrunc,fsync",
]
for cmd in dds:
    rc, out = run([ADB, "shell", cmd], timeout=90)
    log(f"{cmd} -> rc={rc} {out[-160:]!r}")
    if rc != 0: sys.exit(1)

head_bytes = open(HEAD, 'rb').read()
tail_bytes = open(TAIL, 'rb').read()
checks = [
    ("dd if=/dev/block/sda bs=4096 skip=1 count=2", head_bytes[4096:3*4096], "primary hdr+entries"),
    (f"dd if=/dev/block/sda bs=4096 skip={backup_ent_lba} count=1", tail_bytes[59*4096:60*4096], "backup entries"),
    (f"dd if=/dev/block/sda bs=4096 skip={backup_hdr_lba} count=1", tail_bytes[63*4096:64*4096], "backup hdr"),
]
for cmd, want, label in checks:
    r = subprocess.run([ADB, "exec-out", cmd], capture_output=True, timeout=90)
    ok = r.returncode == 0 and r.stdout == want
    log(f"verify {label}: {'OK' if ok else 'MISMATCH'} (got {len(r.stdout)} want {len(want)})")
    if not ok: sys.exit(1)

log("carved GPT written and verified on LUN0")
run([ADB, "reboot", "bootloader"], timeout=30)
if not wait_d00d(): sys.exit(1)
time.sleep(0.5)
for part in ("boot_a", "boot_b"):
    rc, out = run([FB, "flash", part, LOADER], timeout=90)
    log(f"flash {part} rc={rc} {out[-220:]!r}")
    if rc != 0: sys.exit(1)
log("recovery intentionally left as OrangeFox for future GPT maintenance")
rc, out = run([FB, "reboot"], timeout=30)
log(f"reboot rc={rc} {out[-150:]!r}")
log("dd_gpt_continue done")
