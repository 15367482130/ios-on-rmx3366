import sys, time, os

FLDIR = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1'
sys.path.insert(0, FLDIR)
import fb_libusb

fb = fb_libusb.open_fastboot(0x4EE0, tries=5, delay=2.0)
print('open product reply:', fb.cmd('getvar:product'), flush=True)
print('result before stop:', fb.cmd('getvar:result'), flush=True)

r = fb.cmd('oem stop', timeout=15000)
print('oem stop reply:', r, flush=True)

# poll until kernel returns (result no longer 'running')
idle = False
t0 = time.time()
while time.time() - t0 < 45:
    time.sleep(3)
    try:
        res = fb.cmd('getvar:result', timeout=10000)
        print(f'{time.time()-t0:.1f}s result={res!r}', flush=True)
        if not str(res).startswith('OKAYrunning'):
            idle = True
            break
    except Exception as e:
        print(f'poll error: {e}', flush=True)

if not idle:
    print('kernel did not return within 45s after oem stop; not sending further commands', flush=True)
    sys.exit(2)

# loader idle now: run oem flashstate (populates loader log with fb_scan partition list)
r = fb.cmd('oem flashstate', timeout=15000)
print('oem flashstate:', r, flush=True)
r = fb.cmd('oem log', timeout=60000)
print('oem log cmd:', r, flush=True)
out_log = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\loader_flashstate_log.txt'
fb.read_stream('upload', out_log)
txt = open(out_log, 'rb').read().decode('utf-8', 'replace')
print(f'=== loader log ({len(txt)} bytes), UFS/part lines ===', flush=True)
for ln in txt.splitlines():
    lo = ln.lower()
    if any(k in lo for k in ('ufs', 'part', 'darwin', 'block', 'gpt', 'flash', 'boot_', 'logfs', 'userdata', 'super')) and 'firmware table' not in lo:
        print('  L:', ln[:220], flush=True)

# Test loader reading a GPT partition via part_bio + BlockIo read_blocks (read-only)
r = fb.cmd('oem readpart logfs', timeout=20000)
print('oem readpart logfs reply:', r, flush=True)
if str(r).startswith('OKAY'):
    out_fs = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\logfs_read.bin'
    fb.read_stream('upload', out_fs)
    d = open(out_fs, 'rb').read()
    print(f'logfs read {len(d)} bytes, first 64 bytes hex:', d[:64].hex(), flush=True)
