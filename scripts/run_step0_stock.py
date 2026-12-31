import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
STOCK_LOADER = FLDIR + r'/loader-logfix.img'
PAY = W + r'/itn-native-step0.bin'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


rc, out = run([FB, 'flash', 'recovery', STOCK_LOADER], timeout=90)
print('flash recovery stock loader rc=', rc, out[-120:], flush=True)
if rc != 0:
    sys.exit(3)
run([FB, 'reboot', 'recovery'], timeout=30)

t0 = time.time()
up = False
while time.time() - t0 < 150:
    rc, out = run([PY, FL, 'getvar', 'product'], timeout=35, cwd=FLDIR)
    if rc == 0 and 'xnuloader' in out:
        up = True
        print(f'stock xnuloader up in {time.time()-t0:.1f}s', flush=True)
        break
    time.sleep(3)
if not up:
    sys.exit('loader did not come up')

rc, out = run([PY, FL, 'flash', STOCK_LOADER, '../system.apfs', PAY], timeout=700, cwd=FLDIR)
open(W + '/step0_flash_out.txt', 'w').write(out)
print(f'step0 flash rc={rc} tail={out[-200:]}', flush=True)
if rc != 0:
    sys.exit(5)

for tag, w in (('l1', 12), ('l2', 15), ('l3', 18)):
    time.sleep(w)
    lp = W + f'/step0_{tag}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=180, cwd=FLDIR)
    print(f'{tag} oem log rc={rc} {out[-150:]}', flush=True)
    if os.path.exists(lp):
        raw = open(lp, 'rb').read()
        txt = raw.decode('latin1', 'replace')
        kls = []
        for ln in txt.splitlines():
            pr = sum(1 for c in ln if 32 <= ord(c) < 127 or c == '\t')
            if len(ln) > 0 and pr / len(ln) < 0.85:
                continue
            lo = ln.lower()
            if ('ufs' in lo or 'native' in lo or 'panic' in lo or 'var_store' in lo or 'darwin' in lo) and 'firmware table' not in ln and not ln.startswith('cmdline'):
                kls.append(ln)
        print(f'  size={len(raw)} matched={len(kls)}', flush=True)
        for ln in kls[:100]:
            print('    K:', ln[:240], flush=True)
        if len(kls) > 100:
            print('    ... last 30 ...', flush=True)
            for ln in kls[-30:]:
                print('    K:', ln[:240], flush=True)
