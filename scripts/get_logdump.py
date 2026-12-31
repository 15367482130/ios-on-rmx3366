import sys
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb

fb = fb_libusb.open_fastboot()
r = fb.cmd('oem readpart logdump', timeout=60000)
print('oem readpart logdump ->', repr(r))
if r.startswith('OKAY'):
    fb.read_stream('upload', sys.argv[1], timeout=120000)
