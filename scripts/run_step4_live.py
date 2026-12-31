import os, struct, hashlib, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
PY = sys.executable
PAY4 = W + r'/itn-peek-step4.bin'

# offline verify payload kernel md5 == mach-native-write md5 before touching phone
ref = hashlib.md5(open(W + '/mach-native-write', 'rb').read()).hexdigest()
d = open(PAY4, 'rb').read()
n = struct.unpack_from('<I', d, 24)[0]
h = hashlib.md5(d[32:32 + n]).hexdigest()
print(f'payload kernel md5={h} ref={ref} match={h==ref}', flush=True)
assert h == ref


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


rc, out = run([PY, FL, 'getvar', 'product'], timeout=40, cwd=FLDIR)
print('initial getvar:', rc, out.strip()[-120:], flush=True)
if rc != 0 or 'xnuloader' not in out:
    sys.exit('loader not responsive')

rc, out = run([PY, FL, 'flash', FLDIR + '/loader-logfix.img', '../system.apfs', PAY4], timeout=700, cwd=FLDIR)
open(W + '/fix_s4_flash.txt', 'w').write(out)
print(f'step4 flash rc={rc} tail={out[-250:]!r}', flush=True)

for tag, w in (('l1_8s', 8), ('l2_18s', 10), ('l3_30s', 12), ('l4_45s', 15)):
    time.sleep(w)
    lp = W + f'/fix_s4_{tag}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=100, cwd=FLDIR)
    print(f'{tag} oem log rc={rc} {out[-160:]!r}', flush=True)
    if rc == 0 and os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        kls = [ln for ln in txt.splitlines() if any(k in ln.lower() for k in ('ufs', 'native', 'diag', 'ring', 'r0', 'panic', 'var_store', 'darwin', 'abort'))]
        open(W + f'/fix_s4_{tag}_ufs.txt', 'w', encoding='utf-8').write('\n'.join(kls))
        print(f'  chars={len(txt)} ufs_lines={len(kls)}', flush=True)
        for ln in kls:
            if 'firmware table' not in ln:
                print('    K:', ln[:240], flush=True)
