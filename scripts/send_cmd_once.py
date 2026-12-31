import sys
FLDIR = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1'
sys.path.insert(0, FLDIR)
import fb_libusb

cmd = sys.argv[1]
to = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
fb = fb_libusb.open_fastboot(0x4EE0, tries=3, delay=1)
r = fb.cmd(cmd, timeout=to)
print('REPLY:', repr(r))
