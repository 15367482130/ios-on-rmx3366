"""Flash loader image into ABL fastboot recovery via pyusb (robust 64 KiB chunks)."""
import sys, time, os
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb as F

img = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\loader-ufs15.img'
d = open(img, 'rb').read()
fb = F.open_fastboot(0xD00D, tries=8, delay=2.0)
print('connected', fb.dev.bus, fb.dev.address, 'image', os.path.basename(img), len(d), flush=True)
t0 = time.time()
fb.download(d, chunk_report=False)
print('download OK in %.1fs' % (time.time() - t0), flush=True)
r = fb.cmd('flash:recovery', timeout=120000)
print('flash:recovery ->', r, flush=True)
assert r.startswith('OKAY'), r
r = fb.cmd('reboot-recovery', timeout=20000)
print('reboot-recovery ->', r, flush=True)
