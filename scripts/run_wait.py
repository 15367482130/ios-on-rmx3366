import sys, time
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb

payload = sys.argv[1]
fb = fb_libusb.open_fastboot(0x4EE0, tries=10, delay=1.0)
r = fb.cmd('oem stop', timeout=15000)
print('oem stop:', r, flush=True)
ok = False
for i in range(120):
    time.sleep(1)
    try:
        r = fb.cmd('getvar:result', timeout=5000)
    except Exception as e:
        print('getvar err', e, flush=True)
        continue
    print('result:', r, flush=True)
    if 'returned' in r:
        ok = True
        break
if not ok:
    raise SystemExit('kernel did not return; not downloading')
time.sleep(1)
print('downloading', payload, flush=True)
fb.download(open(payload, 'rb').read())
r = fb.cmd('oem run', timeout=30000)
print('oem run:', r, flush=True)
