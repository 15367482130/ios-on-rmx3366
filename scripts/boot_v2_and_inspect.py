import subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = BASE + r'/work/loader-peek.img'
PY = sys.executable

def run(args, timeout=60, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)

rc, out = run([FB, 'flash', 'recovery', IMG], timeout=90)
print('flash recovery rc=', rc, out[-200:], flush=True)
assert rc == 0
run([FB, 'reboot', 'recovery'], timeout=30)

t0 = time.time()
up = False
while time.time() - t0 < 150:
    rc, out = run([PY, FL, 'getvar', 'product'], timeout=12, cwd=FLDIR)
    if 'xnuloader' in out:
        up = True
        print(f'xnuloader up after {time.time()-t0:.1f}s: {out.strip()[:100]}', flush=True)
        break
    time.sleep(2)
if not up:
    print('xnuloader did NOT come up in 150s')
    sys.exit(1)

# read-only default snapshot (no oem run, no reboot)
rc, out = run([PY, BASE + r'/work/dbg_client.py', BASE + r'/work/dbg_default.bin'], timeout=180)
print(out, flush=True)
