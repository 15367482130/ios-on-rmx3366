import sys, time
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb as F

OUT = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\wifi_persist_b1_logdump.bin'
fb = F.open_fastboot(0x4EE0, tries=8, delay=2.0)
r = fb.cmd('oem readpart logdump', timeout=120000)
print('oem readpart logdump ->', r.strip(), flush=True)
assert r.startswith('OKAY'), r
t0 = time.time()
n = fb.read_stream('upload', OUT, timeout=180000)
print('fetched %d bytes in %.1fs' % (n, time.time() - t0), flush=True)
