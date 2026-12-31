import sys, time
FLDIR = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1'
sys.path.insert(0, FLDIR)
import fb_libusb, usb.core, usb.backend.libusb1


def pids():
    b = usb.backend.libusb1.get_backend(find_library=lambda x: FLDIR + r'/libusb-1.0.dll')
    return [hex(x.idProduct) for x in usb.core.find(find_all=True, backend=b) if x.idVendor == 0x18D1]


fb = fb_libusb.open_fastboot(0x4EE0, tries=2, delay=1)
try:
    print('reboot reply:', fb.cmd('reboot', timeout=8000), flush=True)
except Exception as e:
    print('reboot cmd exception:', e, flush=True)
t0 = time.time()
time.sleep(3)
got = False
while time.time() - t0 < 45:
    ps = pids()
    if '0x4ee0' in [p.lower() for p in ps]:
        try:
            fb2 = fb_libusb.open_fastboot(0x4EE0, tries=1, delay=1)
            pr = fb2.cmd('getvar:product', timeout=8000)
            print(f'{time.time()-t0:.1f}s responsive xnuloader: {pr}', flush=True)
            got = True
            break
        except Exception as e:
            print(f'{time.time()-t0:.1f}s enumerating... {type(e).__name__}', flush=True)
            time.sleep(3)
            continue
    time.sleep(2)
if not got:
    print('reboot did not bring back responsive xnuloader; PIDs=', pids(), flush=True)
