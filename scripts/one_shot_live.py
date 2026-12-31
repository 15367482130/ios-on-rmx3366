import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
STOCK_LOADER = FLDIR + r'/loader-logfix.img'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable

PAY = os.path.abspath(sys.argv[1])
TAG = sys.argv[2]


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


# Reuse already-running clean xnuloader if responsive; otherwise flash via ABL D00D
rc_chk, out_chk = run([PY, FL, 'getvar', 'product'], timeout=25, cwd=FLDIR)
if rc_chk == 0 and 'xnuloader' in out_chk:
    print('already in clean responsive xnuloader; skipping re-flash of loader', flush=True)
    up = True
else:
    # ensure stock loader is flashed & cleanly booted via ABL recovery
    rc, out = run([FB, 'flash', 'recovery', STOCK_LOADER], timeout=90)
    if rc != 0:
        sys.exit(3)
    run([FB, 'reboot', 'recovery'], timeout=30)
    up = False
print('fastboot flash recovery stock loader rc=', rc, out[-120:], flush=True)
if rc != 0:
    sys.exit(3)
run([FB, 'reboot', 'recovery'], timeout=30)

t0 = time.time()
up = False
while time.time() - t0 < 150:
    rc, out = run([PY, FL, 'getvar', 'product'], timeout=35, cwd=FLDIR)
    if rc == 0 and 'xnuloader' in out:
        up = True
        print(f'xnuloader up in {time.time()-t0:.1f}s', flush=True)
        break
    time.sleep(3)
if not up:
    sys.exit('loader did not come up')

# full flash (2.7GB system.apfs + payload) and oem run
rc, out = run([PY, FL, 'flash', STOCK_LOADER, '../system.apfs', PAY], timeout=700, cwd=FLDIR)
with open(W + f'/{TAG}_flash.txt', 'w') as f:
    f.write(out)
print(f'{TAG} flash rc={rc} tail={out[-220:]!r}', flush=True)
if rc != 0:
    sys.exit(5)

# live oem log reads (NO oem stop)
for idx, wait_s in enumerate((15, 15, 15), 1):
    time.sleep(wait_s)
    lp = W + f'/{TAG}_live{idx}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=180, cwd=FLDIR)
    print(f'{TAG} live log {idx} rc={rc} {out[-160:]!r}', flush=True)
    if os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        lines = txt.splitlines()
        kls = [ln for ln in lines if any(k in ln.lower() for k in ('ufs', 'native', 'diag', 'step', 'ring', 'pre-ring', 'rung', 'panic', 'var_store', 'darwin', 'abort', 'smmu', 'r0'))]
        print(f'  chars={len(txt)} lines={len(lines)} matched={len(kls)}', flush=True)
        for ln in kls[-60:]:
            print('    K:', ln[:240], flush=True)
        # also print loader heartbeat summary lines in log
        hbs = [ln for ln in lines if 'heartbeat' in ln or 'kernel has logged' in ln]
        for ln in hbs[-6:]:
            print('    HB:', ln[:240], flush=True)
