import sys
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb

fb = fb_libusb.open_fastboot(0x4EE0, tries=10, delay=1.0)
r = fb.cmd('oem lastlog', timeout=20000)
print('oem lastlog ->', repr(r))
if r.startswith('OKAY'):
    fb.read_stream('upload', sys.argv[1], timeout=60000)
