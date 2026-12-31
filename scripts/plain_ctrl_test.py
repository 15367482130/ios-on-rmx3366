import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
PY = sys.executable
sys.path.insert(0, W)
from dbg_client import stage_and_upload, fbmod, clear_eps

# ensure current loader responsive
r = subprocess.run([PY, FL, 'getvar', 'product'], cwd=FLDIR, capture_output=True, text=True, timeout=30)
print('initial getvar:', r.returncode, r.stdout.strip()[-100:], flush=True)

# upload plain payload via download: and run
pay = open(W + r'/itn-fixed-plain.bin', 'rb').read()
fb = fbmod.open_fastboot(0x4EE0, tries=5, delay=1.5)
try:
    print('getvar:', fb.cmd('getvar:product', timeout=8000), flush=True)
    t0 = time.time()
    fb.download(pay)
    print(f'download OK in {time.time()-t0:.1f}s', flush=True)
    r = fb.cmd('oem run', timeout=20000)
    print('oem run reply:', repr(r), flush=True)
except Exception as e:
    print('run error:', type(e).__name__, e, flush=True)
finally:
    try:
        m.usb.util.dispose_resources(fb.dev)
    except Exception:
        pass

# observe via safe default snapshots only (stage_and_upload has clear_halt + getvar warmup)
for tag, w in (('p10', 10), ('p25', 15), ('p40', 15)):
    time.sleep(w)
    outp = W + f'/plain_ctrl_{tag}.bin'
    try:
        stage_and_upload('oem screenshot', outp)
        b = open(outp, 'rb').read()
        import struct
        llen = struct.unpack_from('<Q', b, 0x10)[0]
        lr = b[0x30:0x70].split(b'\0')[0].decode('latin1', 'replace')
        txt = b[0x10000:0x10000 + min(llen, 0xff000)].decode('utf-8', 'replace')
        print(f'=== {tag}: last_result={lr!r} log_len={llen} ===', flush=True)
        lines = txt.splitlines()
        for ln in lines[-30:]:
            print('  LD:', ln[:240], flush=True)
    except Exception as e:
        print(f'{tag} snapshot failed: {type(e).__name__}: {e}', flush=True)
        break
