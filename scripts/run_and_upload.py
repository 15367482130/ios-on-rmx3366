import sys, time
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb

payload, out = sys.argv[1], sys.argv[2]
wait = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
fb = fb_libusb.open_fastboot(0x4EE0, tries=10, delay=1.0)
print('stop ->', fb.cmd('oem stop', timeout=15000))
time.sleep(2)
fb.download(open(payload, 'rb').read(), chunk_report=False)
print('run ->', fb.cmd('oem run', timeout=30000))
time.sleep(wait)
# Do NOT send 'oem log' here: on an idle loader it would replace the staged
# loader+kernel log with a loader-only slice. Just drain what write_logs staged.
fb.read_stream('upload', out, timeout=60000)
