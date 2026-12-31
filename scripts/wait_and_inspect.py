import subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
PY = sys.executable


def run(args, timeout=40, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


t0 = time.time()
up = False
while time.time() - t0 < 90:
    rc, out = run([PY, FL, 'getvar', 'product'], timeout=30, cwd=FLDIR)
    if rc == 0 and 'xnuloader' in out:
        up = True
        print(f'xnuloader responsive after {time.time()-t0:.1f}s', flush=True)
        break
    time.sleep(3)

if not up:
    print('xnuloader not responsive in 90s')
    sys.exit(1)

rc, out = run([PY, BASE + r'/work/dbg_client.py', BASE + r'/work/dbg_default.bin'], timeout=180)
print(out, flush=True)
