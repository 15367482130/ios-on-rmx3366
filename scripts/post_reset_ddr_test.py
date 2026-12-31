import importlib.util, re, subprocess, sys, time
import usb.core

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
spec = importlib.util.spec_from_file_location('fbmod', FL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
sys.path.insert(0, W)
from dbg_client import stage_and_upload

# 1) upload payload only and oem run
pay = open(W + r'/itn-peek-step3.bin', 'rb').read()
fb = m.open_fastboot(0x4EE0, tries=3, delay=1)
try:
    print('pre getvar:', fb.cmd('getvar:product', timeout=8000), flush=True)
    fb.download(pay)
    print('payload downloaded OK', flush=True)
    t0 = time.time()
    try:
        r = fb.cmd('oem run', timeout=15000)
        print('oem run reply:', r, f'in {time.time()-t0:.2f}s', flush=True)
    except Exception as e:
        print(f'oem run exception after {time.time()-t0:.2f}s: {type(e).__name__} {e}', flush=True)
finally:
    try:
        m.usb.util.dispose_resources(fb.dev)
    except Exception:
        pass

# 2) passively wait for fresh xnuloader to re-enumerate and respond
t0 = time.time()
up = False
while time.time() - t0 < 90:
    r = subprocess.run(['python3', FL, 'getvar', 'product'], cwd=FLDIR, capture_output=True, text=True, timeout=30)
    if r.returncode == 0 and 'xnuloader' in (r.stdout or ''):
        up = True
        print(f'fresh xnuloader responsive after {time.time()-t0:.1f}s', flush=True)
        break
    time.sleep(2)
if not up:
    sys.exit('xnuloader did not come back in 90s')

# 3) read 8MB physical RAM starting at 0x203000000 via VA==PA identity map
for idx, (pa, size) in enumerate(((0x203000000, 0x800000), (0x20b000000, 0x400000))):
    out = W + f'/post_reset_ram_{idx}.bin'
    try:
        ok = stage_and_upload(f'oem screenshot {pa:x} {size:x}', out)
        b = open(out, 'rb').read()
        nz = sum(1 for x in b if x)
        print(f'RAM [{pa:#x}, +{size:#x}): ok={ok} nonzero_bytes={nz}/{len(b)}', flush=True)
        strs = [mm.group().decode() for mm in re.finditer(rb'[\x20-\x7e]{12,}', b)]
        print(f'  strings>=12 count={len(strs)}', flush=True)
        for s in strs[:40]:
            print('    S:', s[:140], flush=True)
        ufs = [s for s in strs if 'ufs' in s.lower() or 'panic' in s.lower() or 'darwin' in s.lower()]
        print('  interesting strings count:', len(ufs), flush=True)
        for s in ufs[-40:]:
            print('    U:', s[:180], flush=True)
    except Exception as e:
        print(f'RAM read {idx} err: {type(e).__name__}: {e}', flush=True)
        break
