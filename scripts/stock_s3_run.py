import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = W + r'/loader-peek.img'
PAY3 = W + r'/itn-peek-step3.bin'
PY = sys.executable


def run(args, timeout=900, cwd=FLDIR):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


t0 = time.time()
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY3], timeout=600)
print(f'flash rc={rc} in {time.time()-t0:.1f}s tail={out[-300:]!r}', flush=True)

time.sleep(20)
rc, out = run([PY, FL, 'oem', 'stop'], timeout=40)
print(f'oem stop rc={rc} {out[-200:]!r}', flush=True)
time.sleep(6)

logp = W + r'/stock_s3_log.txt'
rc, out = run([PY, FL, 'log', logp], timeout=180)
print(f'oem log rc={rc} {out[-200:]!r}', flush=True)
if os.path.exists(logp):
    b = open(logp, 'rb').read()
    print('log file bytes:', len(b), 'head:', b[:80])
    txt = b.decode('utf-8', 'replace')
    lines = txt.splitlines()
    print('total lines:', len(lines))
    for ln in lines:
        if any(k in ln.lower() for k in ('ufs', 'native', 'diag', 'panic', 'var_store', 'darwin', 'panic')):
            print('  K:', ln[:240])
