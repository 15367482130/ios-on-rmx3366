import sys, time, os
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb

prefix = sys.argv[1]
total = float(sys.argv[2])
interval = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
t0 = time.time()
fb = fb_libusb.open_fastboot(0x4EE0, tries=10, delay=1.0)
print('poll device', fb.dev.bus, fb.dev.address, flush=True)
while True:
    el = time.time() - t0
    if el >= total:
        break
    time.sleep(interval)
    el = time.time() - t0
    try:
        r = fb.cmd('oem log', timeout=10000)
        if not r.startswith('OKAY'):
            print('oem log ->', repr(r), flush=True)
            break
        out = '%s_%06.1f.txt' % (prefix, el)
        fb.read_stream('upload', out, timeout=20000)
    except Exception as e:
        print('ERR at %.1fs: %s: %s' % (el, type(e).__name__, e), flush=True)
        break
