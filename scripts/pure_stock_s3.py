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


rc, out = run([PY, FL, 'getvar', 'product'], timeout=40)
print('warm getvar:', rc, out[-100:], flush=True)
if rc != 0 or 'xnuloader' not in out:
    sys.exit('loader not responsive')

# pure stock flash, NO hook calls anywhere
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY3], timeout=600)
with open(W + '/pure_s3_flash_out.txt', 'w') as f:
    f.write(out)
print('flash rc=', rc, 'tail=', out[-400:], flush=True)

time.sleep(15)
rc, out = run([PY, FL, 'oem', 'stop'], timeout=45)
print('oem stop rc=', rc, out[-150:], flush=True)
time.sleep(8)

logp = W + r'/pure_s3_log.txt'
rc, out = run([PY, FL, 'log', logp], timeout=180)
print('oem log rc=', rc, out[-200:], flush=True)
if os.path.exists(logp):
    b = open(logp, 'rb').read()
    print('log bytes:', len(b), 'head:', b[:60])
    txt = b.decode('utf-8', 'replace')
    lines = txt.splitlines()
    print('lines:', len(lines))
    for ln in lines:
        if any(k in ln.lower() for k in ('ufs', 'native', 'diag', 'panic', 'var_store', 'darwin', 'writes into')):
            print('  K:', ln[:240])
