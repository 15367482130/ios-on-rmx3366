"""One-click re-enter persistent iOS (var_store on UFS darwin, Wi-Fi + Bluetooth enabled).
Usage: python work/persistent_ios.py [payload.bin]
- If phone is in ABL Fastboot (D00D): ensures loader-ufs15.img in recovery and boots into it.
- If phone is in xnuloader (4EE0): reuses it (resets cleanly if a kernel is still running).
- Default: itn-final-epoch.bin rebuilt each run with the host's current epoch= from
  itn-final-persist.bin (official kernel + fixed var_store ramdisk + fw/mac +
  wifi_rails wifi=1 + bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024, NO loader_return_after).
  The dynamic epoch= is required because this phone's UEFI has no date clock and this
  loader has no PMIC-RTC fallback, so without epoch= iOS starts at 1970-01-01.
  Optional explicit payload: itn-wifi-bt-persist.bin (with loader_return_after=120), itn-varfixed2.bin (wifi=0).
"""
import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
ONCE = W + r'/send_cmd_once.py'
RECOV = W + r'/flash_recovery_usb.py'
LOADER = W + r'/loader-ufs15.img'
INJECT = W + r'/inject_epoch.py'
PAY = sys.argv[1] if len(sys.argv) > 1 else W + r'/itn-final-epoch.bin'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable


def run(args, timeout=120, cwd=FLDIR):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()


if len(sys.argv) <= 1:
    rc, out = run([PY, INJECT], timeout=30)
    if rc != 0:
        sys.exit('epoch injection failed: ' + out[-200:])
    print('epoch refreshed: ' + out.splitlines()[0], flush=True)


def pids():
    code = ("import usb.core, usb.backend.libusb1; "
            "b=usb.backend.libusb1.get_backend(find_library=lambda x: r'" + FLDIR + "\\libusb-1.0.dll'); "
            "print(','.join(hex(x.idProduct) for x in usb.core.find(find_all=True, backend=b) if x.idVendor==0x18D1))")
    return run([PY, '-c', code], timeout=20)[1].lower()


def ensure_loader():
    ps = pids()
    if '0xd00d' in ps:
        # Use pyusb 64 KiB chunked download (fastboot.exe can wedge the ABL endpoint)
        rc, out = run([PY, RECOV, LOADER], timeout=180)
        if rc != 0:
            sys.exit('flash recovery failed: ' + out[-200:])
        time.sleep(5)
        return True  # full flash needed after entering fresh loader from cold recovery
    if '0x4ee0' in ps:
        # send clean oem stop first if running
        try:
            run([PY, ONCE, 'oem stop', '12000'], timeout=30)
            t0 = time.time()
            while time.time() - t0 < 45:
                rc, out = run([PY, FL, 'getvar', 'result'], timeout=20)
                if rc == 0 and 'running' not in out:
                    return False  # resident ramdisk still in RAM -> fast run possible
                time.sleep(3)
        except Exception:
            pass
        # fallback software reboot into clean xnuloader
        try:
            run([PY, ONCE, 'reboot', '8000'], timeout=25)
        except Exception:
            pass
        time.sleep(5)
        t0 = time.time()
        while time.time() - t0 < 45:
            if '0x4ee0' in pids():
                rc, out = run([PY, FL, 'getvar', 'product'], timeout=20)
                if rc == 0 and 'xnuloader' in out:
                    return True  # after loader reboot RAM content of resident window not guaranteed -> full flash
            time.sleep(2)
        sys.exit('could not return to clean xnuloader')
    sys.exit('Phone USB not found. Please enter Fastboot (Power + Vol Down) first.')


# Always do a clean full flash into a freshly reset xnuloader: verified 100% reliable.
need_full_flash = True
# Reset loader cleanly via software reboot if currently in 4EE0 so CPU cores and RAM are fresh
if '0x4ee0' in pids():
    run([PY, ONCE, 'reboot', '8000'], timeout=25)
    time.sleep(5)
    t0 = time.time()
    while time.time() - t0 < 45:
        if '0x4ee0' in pids():
            rc, out = run([PY, FL, 'getvar', 'product'], timeout=20)
            if rc == 0 and 'xnuloader' in out:
                break
        time.sleep(2)
else:
    ensure_loader()

print('Running clean full flash (2.7GB system.apfs + payload)...', flush=True)
rc, out = run([PY, FL, 'flash', LOADER, BASE + r'/baseline/system.apfs', PAY], timeout=700)

print('done rc=', rc, out[-200:], flush=True)
if rc == 0:
    time.sleep(25)
    lp = W + r'\persistent_last_boot_log.txt'
    run([PY, FL, 'log', lp], timeout=90)
    if os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        for ln in txt.splitlines():
            if ('var_store' in ln and ('back in' in ln or 'slot ' in ln or 'watching' in ln or 'no store' in ln)) or \
               ('wifi:' in ln and ('THE RADIO IS UP' in ln or 'normal startup ended' in ln or
                                   'UNCLEAN' in ln or 'the radio\'s supplies' in ln or 'radio\'s address' in ln)):
                print(' ', ln.strip()[:220], flush=True)
