import subprocess, sys, time, os

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = BASE + r'/work/loader-peek.img'
PAY3 = BASE + r'/work/itn-peek-step3.bin'
PY = sys.executable
W = BASE + r'/work'


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


# 1) confirm fresh xnuloader responsive
rc, out = run([PY, FL, 'getvar', 'product'], timeout=30, cwd=FLDIR)
print('pre getvar:', rc, out.strip()[-120:], flush=True)
if 'xnuloader' not in out:
    print('loader not responsive, abort before flash')
    sys.exit(1)

# 2) upload system.apfs + step3 payload and oem run (proven rc=0 path)
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY3], timeout=900, cwd=FLDIR)
print('flash step3 rc=', rc, 'tail=', out[-300:], flush=True)

# 3) immediate read-only default snapshot (only safe commands)
for tag, delay in (('t0', 0), ('t10', 10), ('t25', 15)):
    if delay:
        time.sleep(delay)
    outp = os.path.join(W, f'obs_{tag}.bin')
    rc, out = run([PY, os.path.join(W, 'dbg_client.py'), outp], timeout=150)
    print(f'=== snapshot {tag} rc={rc} ===', flush=True)
    # print only concise lines from dbg_client output
    for ln in out.splitlines():
        if ln.startswith('  L:') and len(ln) < 140 or any(k in ln for k in ('last_result', 'file size', 'post-upload', 'stage_and_upload', 'unexpected', 'Error')):
            print(ln, flush=True)
