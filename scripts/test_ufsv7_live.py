import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = W + r'/loader-ufs7.img'
PAY = W + r'/itn-ufs5-varstore.bin'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def state():
    try:
        import usb.core, usb.backend.libusb1
        b = usb.backend.libusb1.get_backend(find_library=lambda x: FLDIR + r'/libusb-1.0.dll')
        pids = [hex(x.idProduct) for x in usb.core.find(find_all=True, backend=b) if x.idVendor == 0x18D1]
        return pids
    except Exception as e:
        return ['err:' + str(e)]


print('initial fastboot product:', run([FB, 'getvar', 'product'], timeout=15), flush=True)
print('initial USB PIDs:', state(), flush=True)

rc, out = run([FB, 'flash', 'recovery', IMG], timeout=90)
print('flash recovery loader-ufs7.img rc=', rc, out[-200:], flush=True)
if rc != 0:
    sys.exit(3)
run([FB, 'reboot', 'recovery'], timeout=30)

t0 = time.time()
up = False
last_pids = []
while time.time() - t0 < 120:
    pids = state()
    last_pids = pids
    if '0x4ee0' in [p.lower() for p in pids]:
        rc, out = run([PY, FL, 'getvar', 'product'], timeout=25, cwd=FLDIR)
        if rc == 0 and 'xnuloader' in out:
            up = True
            print(f'v7 xnuloader up in {time.time()-t0:.1f}s: {out[-100:]}', flush=True)
            break
        else:
            print(f'4EE0 enumerated but getvar rc={rc}: {out[-120:]}', flush=True)
    time.sleep(3)

if not up:
    print(f'v7 xnuloader did NOT come up in 120s; last USB PIDs={last_pids}', flush=True)
    sys.exit(2)

# Optional pre-kernel check of loader's own log buffer via getvar? Skip nonstandard commands.
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700, cwd=FLDIR)
with open(W + '/v7_flash_out.txt', 'w') as f:
    f.write(out)
print(f'v7 flash rc={rc} tail={out[-300:]!r}', flush=True)
if rc != 0:
    print('USB PIDs after failed flash:', state(), flush=True)
    # try reading loader log (not live kernel) once
    lp = W + '/v7_loader_log.txt'
    rc2, out2 = run([PY, FL, 'log', lp], timeout=60, cwd=FLDIR)
    print('post-fail loader log rc=', rc2, out2[-150:], flush=True)
    sys.exit(5)

for idx, wait_s in enumerate((15, 20, 25, 30), 1):
    time.sleep(wait_s)
    lp = W + f'/v7_live{idx}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=180, cwd=FLDIR)
    print(f'v7 live log {idx} rc={rc} {out[-160:]!r}', flush=True)
    if os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        lines = txt.splitlines()
        kls = []
        for ln in lines:
            lo = ln.lower()
            if any(k in lo for k in ('ufs', 'darwin', 'var_store', 'var_save', 'rufs', 'partition', 'panic', 'abort',
                                      'springboard', 'backboardd', 'mount', 'block service', 'gpt', 'unit')):
                if 'firmware table' in lo or ln.startswith('cmdline'):
                    continue
                kls.append(ln)
        print(f'  [sample {idx}] chars={len(txt)} lines={len(lines)} matched={len(kls)}', flush=True)
        for ln in kls[:90]:
            print('    L:', ln[:240], flush=True)
        if len(kls) > 90:
            print('    ... last 50 ...', flush=True)
            for ln in kls[-50:]:
                print('    L:', ln[:240], flush=True)
