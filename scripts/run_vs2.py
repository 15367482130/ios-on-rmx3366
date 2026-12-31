import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
ONCE = W + r'/send_cmd_once.py'
IMG = W + r'/loader-ufs15.img'
PAY = W + r'/itn-varfixed2.bin'
PY = sys.executable


def run(args, timeout=120, cwd=FLDIR):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def pids():
    code = ("import usb.core, usb.backend.libusb1; "
            "b=usb.backend.libusb1.get_backend(find_library=lambda x: r'" + FLDIR + "\\libusb-1.0.dll'); "
            "print(','.join(hex(x.idProduct) for x in usb.core.find(find_all=True, backend=b) if x.idVendor==0x18D1))")
    rc, out = run([PY, '-c', code], timeout=20)
    return out


print('initial PIDs:', pids(), flush=True)

# Reboot via loader if in xnuloader to guarantee clean CPU state; if in ABL D00D flash recovery and boot recovery
ps = pids().lower()
if '0x4ee0' in ps:
    rc, out = run([PY, ONCE, 'reboot', '8000'], timeout=30)
    print('reboot send:', rc, out[-80:], flush=True)
    time.sleep(5)
elif '0xd00d' in ps:
    FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
    run([FB, 'flash', 'recovery', IMG], timeout=60)
    run([FB, 'reboot', 'recovery'], timeout=30)
    time.sleep(5)
else:
    sys.exit(f'unexpected USB state {ps}')

t0 = time.time()
clean = False
while time.time() - t0 < 60:
    if '0x4ee0' in pids().lower():
        rc, out = run([PY, FL, 'getvar', 'result'], timeout=25)
        if rc == 0 and 'idle' in out.lower():
            clean = True
            print(f'fresh idle xnuloader in {time.time()-t0:.1f}s', flush=True)
            break
    time.sleep(2)
if not clean:
    sys.exit('failed to reach clean idle xnuloader')


def print_var_lines(tag, path):
    if not os.path.exists(path):
        print(f'[{tag}] missing log file', flush=True)
        return
    txt = open(path, 'rb').read().decode('utf-8', 'replace')
    seen = []
    for ln in txt.splitlines():
        lo = ln.lower()
        if any(k in lo for k in ('var_store', 'var_save', 'takes writes', 'no write', 'into the flash',
                                 'written into', 'blocks into', 'wifi:')) and 'wifi:' not in lo:
            if 'plist' in lo or 'xpcproxy' in lo:
                continue
            s = ln.strip()[:230]
            if not seen or seen[-1][:70] != s[:70]:
                seen.append(s)
    # also check last 5 non-bluetooth lines for context
    non_bt = [ln for ln in txt.splitlines() if 'bluetooth' not in ln.lower() and 'hk-gl' not in ln.lower()]
    print(f'[{tag}] {len(seen)} var lines (log {len(txt)} chars); last non-bt lines:', flush=True)
    for s in non_bt[-6:]:
        print('  TAIL:', s[:200], flush=True)
    for s in seen[:25]:
        print('  V:', s, flush=True)
    if len(seen) > 25:
        print('  ... tail ...', flush=True)
        for s in seen[-20:]:
            print('  V:', s, flush=True)


# ---------------- BOOT 1 ----------------
print('=== BOOT 1 (wifi=0, var_store watch + periodic saves) ===', flush=True)
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700)
print('boot1 flash rc=', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit('boot1 flash failed')

for wait_s in (22, 20, 20):
    time.sleep(wait_s)
    run([PY, FL, 'log', W + r'\vs3_b1_live.txt'], timeout=90)
    print_var_lines('boot1-live', W + r'\vs3_b1_live.txt')

# trigger orderly return
rc, out = run([PY, ONCE, 'oem stop', '15000'], timeout=40)
print('oem stop send:', rc, out[-80:], flush=True)

returned = False
t0 = time.time()
while time.time() - t0 < 80:
    time.sleep(4)
    rc, out = run([PY, FL, 'getvar', 'result'], timeout=25)
    print(f'after stop t+{time.time()-t0:.0f}s result={out.strip()[-45:]!r} (rc={rc})', flush=True)
    if rc == 0 and 'running' not in out:
        returned = True
        break

run([PY, FL, 'log', W + r'\vs3_b1_end.txt'], timeout=90)
print_var_lines('boot1-end', W + r'\vs3_b1_end.txt')
print('boot1 returned cleanly:', returned, flush=True)

if not returned:
    sys.exit('kernel did not return cleanly; skip boot2 in same session')

# ---------------- BOOT 2 ----------------
print('=== BOOT 2 (expect var_store restore from UFS archive) ===', flush=True)
rc, out = run([PY, FL, 'run', PAY], timeout=120)
print('boot2 run rc=', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit('boot2 run failed')

time.sleep(30)
run([PY, FL, 'log', W + r'\vs3_b2_live.txt'], timeout=90)
print_var_lines('boot2-live', W + r'\vs3_b2_live.txt')
