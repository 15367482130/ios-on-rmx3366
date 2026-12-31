import sys, time, os
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb as F

OUT = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\wifi_persist_b1_live.txt'
t0 = time.time()
state = None
while time.time() - t0 < 220:
    try:
        fb = F.open_fastboot(0x4EE0, tries=1, delay=1)
        r = fb.cmd('getvar:result', timeout=8000)
        if r != state:
            print('t=%.0fs result=%s' % (time.time() - t0, r.strip()), flush=True)
            state = r
        if 'running' not in r:
            break
    except Exception as e:
        if state != 'OFFLINE':
            print('t=%.0fs waiting (%s)' % (time.time() - t0, type(e).__name__), flush=True)
            state = 'OFFLINE'
    time.sleep(5)

print('staging log...', flush=True)
fb = F.open_fastboot(0x4EE0, tries=8, delay=2.0)
r = fb.cmd('oem log', timeout=60000)
print('oem log ->', r.strip(), flush=True)
fb.read_stream('upload', OUT)
txt = open(OUT, 'rb').read().decode('utf-8', 'replace')
print('log size', len(txt), flush=True)
keys = ('wifi:', 'var_store:', 'ufs:', 'loader_return', 'the run is about to end', 'UNCLEAN', 'pci_diag_halt')
for ln in txt.splitlines():
    s = ln.strip()
    if any(k in s for k in keys):
        if ('wifi: 15:' in s or 'wifi: 16:' in s) and not any(
                x in s for x in ('THE RADIO', 'supplies', 'normal startup', 'UNCLEAN', 'address', 'fw/')):
            continue
        print(' ', s[:240], flush=True)
