import usb.core, usb.backend.libusb1, time, subprocess, sys

FLDIR = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline/ios-on-rmx3366-exp-v1'
b = usb.backend.libusb1.get_backend(find_library=lambda x: FLDIR + r'/libusb-1.0.dll')
d = None
for i in range(25):
    d = usb.core.find(idVendor=0x18D1, idProduct=0x4EE0, backend=b)
    if d:
        print(f'4ee0 found bus={d.bus} addr={d.address}', flush=True)
        break
    time.sleep(2)
if not d:
    sys.exit('no 4ee0 after 50s')
time.sleep(2)

r = subprocess.run(['python3', FLDIR + r'/fb_libusb.py', 'getvar', 'product'], cwd=FLDIR, capture_output=True, text=True, timeout=30)
print('warm getvar:', r.returncode, r.stdout.strip(), flush=True)

sys.path.insert(0, r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work')
from dbg_client import stage_and_upload

out = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/test_arg_read.bin'
ok = stage_and_upload('oem screenshot 98c92000 100', out)
data = open(out, 'rb').read()
print('arg read ok=', ok, 'size=', len(data), 'head hex=', data[:32].hex(), 'ascii=', data[:32])
