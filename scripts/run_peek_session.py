import importlib.util, os, subprocess, sys, time
import usb.core

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = os.path.join(BASE, 'work')
FLDIR = os.path.join(BASE, 'baseline', 'ios-on-rmx3366-exp-v1')
FL = os.path.join(FLDIR, 'fb_libusb.py')
FB_EXE = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
ADB_EXE = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/adb.exe'
IMG = os.path.join(W, 'loader-peek.img')
PAY3 = os.path.join(W, 'itn-peek-step3.bin')
PAY4 = os.path.join(W, 'itn-peek-step4.bin')
LOG = os.path.join(W, 'peek_session.log')

spec = importlib.util.spec_from_file_location('fbmod', FL)
fbmod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fbmod)
PY = sys.executable


def log(m):
    line = f'{time.strftime("%H:%M:%S")} {m}'
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + ' ' + (r.stderr or '')).replace('\r', '').strip()
    except Exception as e:
        return 1, f'{type(e).__name__}: {e}'


def has_usb_pid(pid):
    d = fbmod.get_dev(pid)
    return d is not None


def get_addr_4ee0():
    d = fbmod.get_dev(0x4EE0)
    return (d.bus, d.address) if d else None


def xnuloader_probe():
    """Return (ok, info). Non-destructive read-only probe with short timeout."""
    d = fbmod.get_dev(0x4EE0)
    if d is None:
        return False, 'no 4EE0'
    fb = None
    try:
        fb = fbmod.Fastboot(d)
        r = fb.cmd('getvar:product', timeout=4500)
        try:
            fbmod.usb.util.dispose_resources(fb.dev)
        except Exception:
            pass
        return (r.startswith('OKAY') and 'xnuloader' in r), r[:80]
    except Exception as e:
        try:
            fbmod.usb.util.dispose_resources(d)
        except Exception:
            pass
        return False, f'{type(e).__name__}'


def wait_xnuloader(timeout_s):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        ok, info = xnuloader_probe()
        if ok:
            return True
        time.sleep(2.5)
    return False


def peek_dump(out_path, tries=2):
    rc, out = run([PY, os.path.join(W, 'peek_dump.py'), out_path, str(tries)], timeout=300)
    log(f'peek_dump -> rc={rc} tail={out[-300:]!r}')
    return rc == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 0x100000


def parse_peek(bin_path, report_name):
    out_file = os.path.join(W, report_name)
    rc, out = run([PY, os.path.join(W, 'peek_parse.py'), bin_path], timeout=60)
    with open(out_file, 'w', encoding='utf-8') as f:
        f.write(out)
    log(f'parse report {report_name} rc={rc} chars={len(out)}')
    for l in out.splitlines():
        if any(k in l for k in ('hit_pa=', 'eph_magic', 'PANIC', 'TICKS', 'SURVIVED', 'needle expected', 'R0 marker')):
            log('  P: ' + l[:220])


def ensure_abl_fastboot():
    # Already ABL fastboot?
    if has_usb_pid(0xD00D):
        log('ABL D00D present')
        return True
    # Try from responsive xnuloader via fastboot reboot-bootloader (cold reset, no buttons)
    ok, info = xnuloader_probe()
    if ok:
        log(f'xnuloader responsive ({info}); sending reboot-bootloader to reach ABL D00D')
        rc, out = run([FB_EXE, 'reboot-bootloader'], timeout=20)
        log(f'fastboot.exe reboot-bootloader rc={rc} {out[-150:]!r}')
        t0 = time.time()
        while time.time() - t0 < 180:
            if has_usb_pid(0xD00D):
                return True
            # If Android ADB comes up, reboot to bootloader via adb (no buttons)
            rc, aout = run([ADB_EXE, 'devices'], timeout=15)
            for ln in aout.splitlines()[1:]:
                parts = ln.split()
                if len(parts) == 2 and parts[1] in ('device', 'recovery') and not parts[0].startswith('emulator'):
                    log(f'ADB {parts[1]} found ({parts[0]}); adb reboot bootloader')
                    run([ADB_EXE, 'reboot', 'bootloader'], timeout=20)
                    time.sleep(5)
            time.sleep(2)
        return has_usb_pid(0xD00D)
    log('Current USB is neither ABL D00D nor responsive xnuloader (likely wedged loader endpoint).')
    return False


def main():
    with open(LOG, 'w', encoding='utf-8') as f:
        f.write(f'{time.strftime("%H:%M:%S")} run_peek_session start\n')
    if not os.path.exists(IMG) or not os.path.exists(PAY3) or not os.path.exists(PAY4):
        log('missing built images/payloads')
        return 2

    if not ensure_abl_fastboot():
        log('STOP: need phone in ABL fastboot (D00D) or responsive xnuloader. No flash performed.')
        return 3

    # Flash peek loader to recovery and boot into it via reboot recovery (proven fast path)
    rc, out = run([FB_EXE, 'flash', 'recovery', IMG], timeout=90)
    log(f'fastboot flash recovery loader-peek.img rc={rc} {out[-200:]!r}')
    if rc != 0:
        return 4
    run([FB_EXE, 'reboot', 'recovery'], timeout=30)
    if not wait_xnuloader(150):
        log('STOP: xnuloader (loader-peek) did not come up responsive')
        return 5
    log('loader-peek xnuloader up and responsive')

    # ---- Phase A: step 3 (non-resetting) to validate peek hook and snapshot retrieval ----
    rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY3], timeout=900, cwd=FLDIR)
    log(f'Phase A flash iOS step3 rc={rc} tail={out[-300:]!r}')
    if rc != 0:
        log('STOP: Phase A flash failed (endpoints wedged?). Aborting before step 4.')
        return 6
    log('Phase A oem run sent; waiting 20s before live peek snapshot')
    time.sleep(20)

    live_ok = peek_dump(os.path.join(W, 'peek_step3_live.bin'), tries=2)
    if live_ok:
        parse_peek(os.path.join(W, 'peek_step3_live.bin'), 'peek_step3_report.txt')
    else:
        log('Phase A live peek failed (non-fatal; will rely on oem log to judge pipeline)')

    # Stop kernel; it returns to loader asynchronously (checks live->stop once a second).
    rc, out = run([PY, FL, 'oem', 'stop'], timeout=45, cwd=FLDIR)
    log(f'Phase A oem stop rc={rc} {out[-160:]!r}')

    # ---- Phase B: single step 4 forensic run ----
    # fb_libusb flash refuses oem ramdisk while busy=1 (returns rc=5 with clean FAIL reply, no stale stream).
    # Retry until kernel has finished returning and loader accepts the new run.
    log('Starting Phase B (step 4 doorbell + 2s DDR cache-flush loop), retrying flash until kernel return settles')
    fl_rc = 1
    for attempt in range(1, 13):
        ok, info = xnuloader_probe()
        log(f'Phase B pre-flash xnuloader probe #{attempt}: ok={ok} info={info}')
        if not ok:
            time.sleep(4)
            continue
        rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY4], timeout=900, cwd=FLDIR)
        log(f'Phase B flash attempt {attempt} rc={rc} tail={out[-220:]!r}')
        if rc == 0:
            fl_rc = 0
            break
        time.sleep(5)
    if fl_rc != 0:
        log('Phase B flash never succeeded after retries')
        return 8

    pre = get_addr_4ee0()
    log(f'post-flash 4EE0 bus/addr = {pre}')
    reset_seen = False
    saw_absent = False
    t0 = time.time()
    while time.time() - t0 < 35:
        cur = get_addr_4ee0()
        if cur is None:
            saw_absent = True
        elif saw_absent or (pre is not None and cur != pre):
            reset_seen = True
            log(f'USB reset/re-enumeration observed at t+{time.time()-t0:.1f}s: {pre} -> {cur}')
            break
        time.sleep(0.5)

    if reset_seen:
        log('Phone reset as expected. Waiting for xnuloader to re-enumerate and respond (no oem log / no oem run in between)...')
        up = wait_xnuloader(150)
        log(f'post-reset xnuloader responsive={up}')
        # Extra settle time to ensure warm-reset DDR is not still being written by late boot drivers
        time.sleep(5)
        okp = peek_dump(os.path.join(W, 'peek_step4_after.bin'), tries=3)
        log(f'post-reset peek snapshot ok={okp}')
        if okp:
            parse_peek(os.path.join(W, 'peek_step4_after.bin'), 'peek_step4_report.txt')
    else:
        log('NO reset observed in 35s after step 4 doorbell! Phone survived doorbell!')
        okp = peek_dump(os.path.join(W, 'peek_step4_after.bin'), tries=2)
        if okp:
            parse_peek(os.path.join(W, 'peek_step4_after.bin'), 'peek_step4_report.txt')
        rc, out = run([PY, FL, 'oem', 'stop'], timeout=40, cwd=FLDIR)
        log(f'step4 oem stop rc={rc} {out[-150:]!r}')
        time.sleep(3)
        rc, out = run([PY, FL, 'log', os.path.join(W, 'step4_live_log.txt')], timeout=150, cwd=FLDIR)
        log(f'step4 live log rc={rc} {out[-150:]!r}')

    log('peek session completed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
