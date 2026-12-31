import sys, time, subprocess
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import usb.core, usb.backend.libusb1

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
FLDIR = BASE + r'\baseline\ios-on-rmx3366-exp-v1'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'


def pids():
    b = usb.backend.libusb1.get_backend(find_library=lambda x: FLDIR + r'\libusb-1.0.dll')
    return [hex(x.idProduct) for x in usb.core.find(find_all=True, backend=b) if x.idVendor == 0x18D1]


print('before USB PIDs:', pids(), flush=True)
if '0xd00d' not in pids():
    sys.path.insert(0, FLDIR)
    import fb_libusb
    try:
        fb = fb_libusb.open_fastboot(0x4EE0, tries=5, delay=1.0)
        r = fb.cmd('reboot-bootloader', timeout=15000)
        print('sent reboot-bootloader ->', repr(r), flush=True)
    except Exception as e:
        print('reboot-bootloader exception:', e, flush=True)
    t0 = time.time()
    while time.time() - t0 < 40:
        if '0xd00d' in pids():
            print(f'D00D back in {time.time()-t0:.1f}s', flush=True)
            break
        time.sleep(1.5)

time.sleep(2)
r = subprocess.run([FB, 'getvar', 'product'], capture_output=True, text=True, timeout=15)
print('fastboot product:', r.returncode, (r.stdout or '').strip(), (r.stderr or '').strip(), flush=True)
