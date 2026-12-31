import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
IMG = W + r'/loader-ufs5.img'
PAY = W + r'/itn-ufs5-varstore.bin'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


# Must start in ABL D00D to flash recovery
rc_d00d, out_d00d = run([FB, 'getvar', 'product'], timeout=15)
print('fastboot getvar product:', rc_d00d, out_d00d.strip()[-100:], flush=True)

rc, out = run([FB, 'flash', 'recovery', IMG], timeout=90)
print('flash recovery loader-ufs5.img rc=', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit(3)
run([FB, 'reboot', 'recovery'], timeout=30)

t0 = time.time()
up = False
while time.time() - t0 < 150:
    rc, out = run([PY, FL, 'getvar', 'product'], timeout=35, cwd=FLDIR)
    if rc == 0 and 'xnuloader' in out:
        up = True
        print(f'v5 xnuloader up in {time.time()-t0:.1f}s', flush=True)
        break
    time.sleep(3)
if not up:
    sys.exit('v5 xnuloader did not come up')

# Pure standard flash (uses original XNUP loader.efi inside v5)
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700, cwd=FLDIR)
with open(W + '/v5_flash_out.txt', 'w') as f:
    f.write(out)
print(f'v5 flash rc={rc} tail={out[-250:]!r}', flush=True)
if rc != 0:
    sys.exit(5)

for idx, wait_s in enumerate((12, 15, 18), 1):
    time.sleep(wait_s)
    lp = W + f'/v5_live{idx}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=180, cwd=FLDIR)
    print(f'v5 live log {idx} rc={rc} {out[-160:]!r}', flush=True)
    if os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        lines = txt.splitlines()
        kls = []
        for ln in lines:
            if 'firmware table' in ln or ln.startswith('cmdline'):
                continue
            lo = ln.lower()
            if any(k in lo for k in ('ufs', 'darwin', 'var_store', 'block', 'write', 'partition', 'panic', 'unit', 'gpt')):
                kls.append(ln)
        print(f'  chars={len(txt)} lines={len(lines)} matched={len(kls)}', flush=True)
        for ln in kls[:120]:
            print('    L:', ln[:240], flush=True)
        if len(kls) > 120:
            print('    ... last 40 ...', flush=True)
            for ln in kls[-40:]:
                print('    L:', ln[:240], flush=True)
