import os, sys, time
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1')
import fb_libusb

fb = fb_libusb.open_fastboot(0x4EE0, tries=10, delay=0.5)
last_big = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\b238_lastbig.bin'
tmp = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\b238_tmp.bin'
end = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\b238_end.bin'
while True:
    try:
        r = fb.cmd('oem log', timeout=15000)
        if not r.startswith('OKAY'):
            time.sleep(0.5)
            continue
        fb.read_stream('upload', tmp)
        size = os.path.getsize(tmp)
        if size > 200000:
            os.replace(tmp, last_big)
        else:
            os.replace(tmp, end)
            print('returned', size, flush=True)
            break
    except Exception as e:
        print('err', e, flush=True)
        try:
            fb.reopen()
        except Exception as e2:
            print('reopen err', e2, flush=True)
            time.sleep(1)
    time.sleep(0.7)
