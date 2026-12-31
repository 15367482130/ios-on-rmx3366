import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable
IMG = W + r'/loader-peek.img'
PAY3 = W + r'/itn-peek-step3.bin'

sys.path.insert(0, W)
from dbg_client import stage_and_upload
import struct


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


import usb.core
rc, out = run([PY, FL, 'getvar', 'product'], timeout=35, cwd=FLDIR)
print('initial getvar:', rc, out.strip()[-120:], flush=True)
if 'xnuloader' not in out:
    print('not in xnuloader; trying fastboot reboot recovery if in ABL', flush=True)
    rc2, out2 = run([FB, 'reboot', 'recovery'], timeout=30)
    print('reboot recovery:', rc2, out2[-120:], flush=True)
    time.sleep(15)

t0 = time.time()
up = False
while time.time() - t0 < 120:
    rc, out = run([PY, FL, 'getvar', 'product'], timeout=30, cwd=FLDIR)
    if rc == 0 and 'xnuloader' in out:
        up = True
        print('loader responsive', flush=True)
        break
    time.sleep(3)
if not up:
    sys.exit('loader not responsive')

rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY3], timeout=900, cwd=FLDIR)
print('flash step3 rc=', rc, 'tail=', out[-250:], flush=True)

for tag, wait_s in (('t5', 5), ('t15', 10), ('t30', 15)):
    time.sleep(wait_s)
    outp = W + f'/fixed_s3_{tag}.bin'
    try:
        ok = stage_and_upload('oem screenshot', outp)
        b = open(outp, 'rb').read()
        if b[:8] != b'HKOSVA01':
            print(tag, 'bad magic', b[:8])
            continue
        llen = struct.unpack_from('<Q', b, 0x10)[0]
        lr = b[0x30:0x70].split(b'\0')[0].decode('latin1', 'replace')
        lbuf = b[0x10000:0x10000 + min(llen, 0xff000)].decode('utf-8', 'replace')
        open(W + f'/fixed_s3_{tag}.log.txt', 'w', encoding='utf-8').write(lbuf)
        print(f'=== {tag}: last_result={lr!r} log_len={llen} ===', flush=True)
        lines = lbuf.splitlines()
        # print new lines after "== XNULOADER run (usb) ==" or last 30 lines
        start = 0
        for i, ln in enumerate(lines):
            if 'XNULOADER run' in ln:
                start = i
        for ln in lines[start:start + 80]:
            print('  LD:', ln[:220], flush=True)
        if len(lines) - start > 80:
            print('  ... tail ...', flush=True)
            for ln in lines[-12:]:
                print('  LD:', ln[:220], flush=True)
    except Exception as e:
        print(f'{tag} snapshot exception: {type(e).__name__}: {e}', flush=True)
        break
