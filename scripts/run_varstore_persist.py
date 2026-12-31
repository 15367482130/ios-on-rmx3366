import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = W + r'/loader-ufs15.img'
PAY = W + r'/itn-varfixed.bin'
PY = sys.executable
sys.path.insert(0, FLDIR)
import usb.core, usb.backend.libusb1


def pids():
    b = usb.backend.libusb1.get_backend(find_library=lambda x: FLDIR + r'/libusb-1.0.dll')
    return [hex(x.idProduct).lower() for x in usb.core.find(find_all=True, backend=b) if x.idVendor == 0x18D1]


def run(args, timeout=120, cwd=FLDIR):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def wait_clean_xnuloader(max_s=60):
    t0 = time.time()
    while time.time() - t0 < max_s:
        if '0x4ee0' in pids():
            rc, out = run([PY, FL, 'getvar', 'product'], timeout=20)
            if rc == 0 and 'xnuloader' in out:
                rc2, out2 = run([PY, FL, 'getvar', 'result'], timeout=20)
                # also probe busy state safely: oem ramdisk none returns OKAY only when idle
                import fb_libusb
                try:
                    fb = fb_libusb.open_fastboot(0x4EE0, tries=1, delay=0.5)
                    pr = fb.cmd('oem ramdisk none', timeout=8000)
                    if pr.startswith('OKAY'):
                        print(f'clean idle xnuloader ready in {time.time()-t0:.1f}s (result={out2.strip()[-30:]})', flush=True)
                        return True
                except Exception as e:
                    print(f'idle probe err: {e}', flush=True)
        time.sleep(2)
    return False


# Ensure a cold-reset loader state via software reboot from xnuloader
if '0x4ee0' in pids():
    try:
        import fb_libusb
        fb = fb_libusb.open_fastboot(0x4EE0, tries=2, delay=1)
        print('sending reboot for clean CPU state:', fb.cmd('reboot', timeout=8000), flush=True)
    except Exception as e:
        print('reboot exception:', e, flush=True)
    time.sleep(4)
    if not wait_clean_xnuloader(60):
        sys.exit('could not reach clean idle xnuloader via software reboot')
else:
    sys.exit('phone not in xnuloader (4EE0)')

# ---------------- BOOT 1 ----------------
print('=== BOOT 1 (var_store watch + archive save on oem stop) ===', flush=True)
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700)
print('boot1 flash rc=', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit('boot1 flash failed')


def fetch_log(path, live=True):
    rc, out = run([PY, FL, 'log', path], timeout=90)
    return rc, out


def print_var_lines(tag, path):
    if not os.path.exists(path):
        print(f'[{tag}] no log file', flush=True)
        return
    txt = open(path, 'rb').read().decode('utf-8', 'replace')
    seen = []
    for ln in txt.splitlines():
        lo = ln.lower()
        if any(k in lo for k in ('var_store', 'var_save', 'takes writes', 'no write', 'rufs_darwin takes',
                                 'written into darwin', 'into the flash', 'loader_return_after')):
            if 'LaunchDaemons' in ln or 'xpcproxy' in ln or 'com.apple.' in lo and 'varstore' not in lo:
                continue
            s = ln.strip()[:220]
            if not seen or seen[-1][:70] != s[:70]:
                seen.append(s)
    print(f'[{tag}] {len(seen)} var lines (log {len(txt)} chars):', flush=True)
    for s in seen[:35]:
        print('  V:', s, flush=True)
    if len(seen) > 35:
        print('  ... tail ...', flush=True)
        for s in seen[-20:]:
            print('  V:', s, flush=True)


time.sleep(30)
fetch_log(W + r'\vs_b1_live.txt')
print_var_lines('boot1-live', W + r'\vs_b1_live.txt')

# trigger orderly return via oem stop (var_save_on_return should ask watcher to save)
import fb_libusb
try:
    fb = fb_libusb.open_fastboot(0x4EE0, tries=3, delay=1)
    print('sending oem stop to save /private/var:', fb.cmd('oem stop', timeout=15000), flush=True)
except Exception as e:
    print('oem stop send err:', e, flush=True)

returned = False
t0 = time.time()
while time.time() - t0 < 100:
    time.sleep(4)
    res = ''
    try:
        import fb_libusb
        fb2 = fb_libusb.open_fastboot(0x4EE0, tries=1, delay=0.5)
        res = fb2.cmd('getvar:result', timeout=8000)
    except Exception as e:
        res = f'ERR {type(e).__name__}'
    print(f'boot1 after stop t+{time.time()-t0:.0f}s result={res!r}', flush=True)
    if isinstance(res, str) and not str(res).startswith('OKAYrunning') and not str(res).startswith('ERR'):
        returned = True
        break

lp1 = W + r'\vs_b1_end.txt'
fetch_log(lp1)
print_var_lines('boot1-end', lp1)
print('boot1 returned cleanly:', returned, flush=True)

if not returned:
    print('kernel did not return within 100s; cannot start boot2 on same session', flush=True)
    sys.exit(2)

# ---------------- BOOT 2 ----------------
print('=== BOOT 2 (expect var_store load restores archive from UFS) ===', flush=True)
rc, out = run([PY, FL, 'run', PAY], timeout=120)
print('boot2 run rc=', rc, out[-200:], flush=True)
if rc != 0:
    sys.exit('boot2 run failed')

time.sleep(35)
lp2 = W + r'\vs_b2_live.txt'
fetch_log(lp2)
print_var_lines('boot2-live', lp2)
