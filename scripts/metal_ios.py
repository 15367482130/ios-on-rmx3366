"""One-click boot of hackiOS on RMX3366 with the Metal test payload.

Usage: python work/metal_ios.py [--system PATH] [--extra "metal=2 metal_profile=1 siri_orb=0"] [--tag NAME]

- rebuilds work/itn-metal-epoch.bin (fresh epoch, rd_metal.apfs, extra boot-args)
- resets the xnuloader (4EE0) with a software reboot if it is running a kernel, then
  flashes loader-ufs15.img + system.apfs (default baseline/system.apfs) + payload
- waits, dumps the log to work/metal_<tag>_log.txt and prints the interesting lines
"""
import argparse
import os
import subprocess
import sys
import time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
ONCE = W + r'/send_cmd_once.py'
RECOV = W + r'/flash_recovery_usb.py'
LOADER = W + r'/loader-ufs15.img'
MKPAY = W + r'/mk_metal_payload.py'
PY = sys.executable

# the runtime python only finds `usb` through this (the scripts run as subprocesses)
os.environ['PYTHONPATH'] = FLDIR + r'\site-packages;' + FLDIR + ';' + os.environ.get('PYTHONPATH', '')

ap = argparse.ArgumentParser()
ap.add_argument('--system', default=BASE + r'/baseline/system.apfs')
ap.add_argument('--extra', default='metal=2 metal_profile=1 siri_orb=0')
ap.add_argument('--tag', default='a')
ap.add_argument('--no-flash', action='store_true')
ap.add_argument('--no-mk', action='store_true')
a = ap.parse_args()

PAY = W + r'/itn-metal-epoch.bin'


def run(args, timeout=120, cwd=FLDIR):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()


def pids():
    code = ("import usb.core, usb.backend.libusb1; "
            "b=usb.backend.libusb1.get_backend(find_library=lambda x: r'" + FLDIR + "\\libusb-1.0.dll'); "
            "print(','.join(hex(x.idProduct) for x in usb.core.find(find_all=True, backend=b) if x.idVendor==0x18D1))")
    return run([PY, '-c', code], timeout=20)[1].lower()


if not a.no_mk:
    rc, out = run([PY, MKPAY, '--extra', a.extra], timeout=60, cwd=W)
    print(out, flush=True)
    if rc != 0:
        sys.exit('payload build failed')

if a.no_flash:
    sys.exit(0)

# clean reset of the loader (hardware reboot via its own command loop)
if '0x4ee0' in pids():
    try:
        run([PY, ONCE, 'reboot', '8000'], timeout=25)
    except Exception as e:
        print('reboot cmd:', e)
    time.sleep(5)
    t0 = time.time()
    ok = False
    while time.time() - t0 < 60:
        if '0x4ee0' in pids():
            rc, out = run([PY, FL, 'getvar', 'product'], timeout=20)
            if rc == 0 and 'xnuloader' in out:
                ok = True
                break
        time.sleep(2)
    if not ok:
        sys.exit('could not return to clean xnuloader')
elif '0xd00d' in pids():
    rc, out = run([PY, RECOV, LOADER], timeout=180)
    if rc != 0:
        sys.exit('flash recovery failed: ' + out[-200:])
    time.sleep(5)
else:
    sys.exit('Phone USB not found. Please enter Fastboot (Power + Vol Down) first.')

print('flashing loader + system=' + os.path.basename(a.system) + ' + payload ...', flush=True)
rc, out = run([PY, FL, 'flash', LOADER, a.system, PAY], timeout=900)
print('flash rc=', rc, out[-300:], flush=True)
if rc != 0:
    sys.exit(1)

for wait_s in (20, 40, 60):
    time.sleep(wait_s)
lp = W + r'\metal_%s_log.txt' % a.tag
try:
    rc, out = run([PY, FL, 'log', lp], timeout=120)
    print('log rc=', rc, out[-120:], flush=True)
except Exception as e:
    print('log dump failed:', e)
if os.path.exists(lp):
    print('log size', os.path.getsize(lp))