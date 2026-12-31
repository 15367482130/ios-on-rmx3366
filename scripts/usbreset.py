import usb.core, usb.util, time, sys
sys.path.insert(0, r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1")
import fb_libusb
for i in range(3):
    dev = usb.core.find(idVendor=0x18d1, idProduct=0x4ee0)
    if dev is None:
        devs = list(usb.core.find(find_all=True))
        print("no dev; all:", [(hex(d.idVendor), hex(d.idProduct), d.address) for d in devs]); time.sleep(2); continue
    print("found", dev.address)
    try:
        dev.reset(); print("reset ok")
    except Exception as e: print("reset err", e)
    time.sleep(1)
    try:
        fb = fb_libusb.Fastboot()
        print("getvar:", fb.cmd("getvar:result", timeout=5000))
        break
    except Exception as e:
        print("cmd err", repr(e))
    time.sleep(2)
