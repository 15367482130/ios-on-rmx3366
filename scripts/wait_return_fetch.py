"""After `loader_return_after=N` run: wait for the kernel to hand control back, then drain
the log the loader composed on return (it stays staged until the next `oem log` / compose).

Usage: python work/wait_return_fetch.py out.txt [max_wait_s]
"""
import sys, time
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb

out = sys.argv[1]
max_wait = int(sys.argv[2]) if len(sys.argv) > 2 else 240
fb = fb_libusb.open_fastboot(0x4EE0, tries=10, delay=1.0)
t0 = time.time()
last = None
while time.time() - t0 < max_wait:
    try:
        r = fb.cmd('getvar:result', timeout=8000)
    except Exception as e:
        r = 'ERR ' + type(e).__name__
    if r != last:
        print('%5.1fs result -> %r' % (time.time() - t0, r), flush=True)
        last = r
    if r.startswith('OKAY') and 'running' not in r and not r.startswith('ERR'):
        break
    time.sleep(3)
else:
    print('still running after', max_wait, 's'); sys.exit(2)

# give the loader a moment to finish write_logs/compose
time.sleep(1)
n = fb.read_stream('upload', out)
print('fetched', n, 'bytes ->', out)
