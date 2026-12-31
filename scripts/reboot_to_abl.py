import importlib.util, subprocess, time, sys

FL = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline/ios-on-rmx3366-exp-v1/fb_libusb.py'
ADB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/adb.exe'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
spec = importlib.util.spec_from_file_location('fbmod', FL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

fb = m.open_fastboot(0x4EE0, tries=3, delay=1.5)
try:
    r = fb.cmd('reboot-bootloader', timeout=8000)
    print('reboot-bootloader reply:', r, flush=True)
except Exception as e:
    print('reboot-bootloader exception:', type(e).__name__, e, flush=True)
try:
    m.usb.util.dispose_resources(fb.dev)
except Exception:
    pass

t0 = time.time()
adb_sent = False
while time.time() - t0 < 150:
    ds = [(d.idVendor, d.idProduct, d.bus, d.address) for d in m.usb.core.find(find_all=True, backend=m._BACKEND) if d.idVendor in (0x18D1, 0x05C6)]
    tag = f't+{time.time()-t0:.1f}s'
    if any(p == 0xD00D for _, p, _, _ in ds):
        print(f'{tag} ABL D00D present! devices={ds}', flush=True)
        sys.exit(0)
    if time.time() - t0 > 10:
        # check adb
        r = subprocess.run([ADB, 'devices'], capture_output=True, text=True, timeout=10)
        lines = r.stdout.splitlines()[1:]
        for ln in lines:
            ps = ln.split()
            if len(ps) == 2 and ps[1] in ('device', 'recovery'):
                if not adb_sent:
                    print(f'{tag} ADB {ps[1]} seen; sending adb reboot bootloader', flush=True)
                    adb_sent = True
                    subprocess.run([ADB, 'reboot', 'bootloader'], timeout=20)
    if int(time.time() - t0) % 5 == 0:
        print(f'{tag} devices={[(hex(v), hex(p), a) for v,p,_,a in ds]}', flush=True)
    time.sleep(2)
print('timeout without D00D; final devices:', ds, flush=True)
sys.exit(1)
