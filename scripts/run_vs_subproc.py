import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
ONCE = W + r'/send_cmd_once.py'
IMG = W + r'/loader-ufs15.img'
PAY = W + r'/itn-varfixed.bin'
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

# 1) clean cold reboot via loader's own reboot (subprocess exits right after, freeing USB handles)
rc, out = run([PY, ONCE, 'reboot', '8000'], timeout=30)
print('reboot send:', rc, out[-100:], flush=True)
time.sleep(5)

t0 = time.time()
clean = False
while time.time() - t0 < 60:
    if '0x4ee0' in pids().lower():
        rc, out = run([PY, FL, 'getvar', 'result'], timeout=25)
        if rc == 0 and ('idle' in out.lower()):
            clean = True
            print(f'fresh idle xnuloader in {time.time()-t0:.1f}s: {out.strip()[-40:]}', flush=True)
            break
        else:
            print(f'waiting idle... {out.strip()[-60:]}', flush=True)
    time.sleep(2)
if not clean:
    sys.exit('failed to reach clean idle xnuloader')

# ---------------- BOOT 1 ----------------
print('=== BOOT 1 flash + var_store watch ===', flush=True)
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700)
print('boot1 flash rc=', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit('boot1 flash failed')


def print_var_lines(tag, path):
    if not os.path.exists(path):
        print(f'[{tag}] missing log file', flush=True)
        return
    txt = open(path, 'rb').read().decode('utf-8', 'replace')
    seen = []
    for ln in txt.splitlines():
        lo = ln.lower()
        if any(k in lo for k in ('var_store', 'var_save', 'takes writes', 'no write', 'into the flash',
                                 'written into', 'blocks into')):
            if 'plist' in lo or 'xpcproxy' in lo or 'com.apple.' in lo and 'varstore' not in lo:
                continue
            s = ln.strip()[:230]
            if not seen or seen[-1][:70] != s[:70]:
                seen.append(s)
    print(f'[{tag}] {len(seen)} lines (log {len(txt)} chars):', flush=True)
    for s in seen[:30]:
        print('  V:', s, flush=True)
    if len(seen) > 30:
        print('  ... tail ...', flush=True)
        for s in seen[-20:]:
            print('  V:', s, flush=True)


time.sleep(28)
run([PY, FL, 'log', W + r'\vs2_b1_live.txt'], timeout=90)
print_var_lines('boot1-live', W + r'\vs2_b1_live.txt')

# trigger orderly return -> hk_var_save_on_return -> archive write
rc, out = run([PY, ONCE, 'oem stop', '15000'], timeout=40)
print('oem stop send:', rc, out[-100:], flush=True)

returned = False
t0 = time.time()
while time.time() - t0 < 90:
    time.sleep(4)
    rc, out = run([PY, FL, 'getvar', 'result'], timeout=25)
    print(f'after stop t+{time.time()-t0:.0f}s result={out.strip()[-50:]!r} (rc={rc})', flush=True)
    if rc == 0 and 'running' not in out:
        returned = True
        break

run([PY, FL, 'log', W + r'\vs2_b1_end.txt'], timeout=90)
print_var_lines('boot1-end', W + r'\vs2_b1_end.txt')
print('boot1 returned cleanly:', returned, flush=True)

if not returned:
    print('kernel did not return cleanly; cannot run boot2 in same session', flush=True)
    sys.exit(2)

# ---------------- BOOT 2 ----------------
print('=== BOOT 2 (var_store load restores /private/var from UFS archive) ===', flush=True)
rc, out = run([PY, FL, 'run', PAY], timeout=120)
print('boot2 run rc=', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit('boot2 run failed')

time.sleep(32)
run([PY, FL, 'log', W + r'\vs2_b2_live.txt'], timeout=90)
print_var_lines('boot2-live', W + r'\vs2_b2_live.txt')
