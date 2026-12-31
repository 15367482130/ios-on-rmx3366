import os, subprocess, sys, time

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = BASE + r'\work'
FLDIR = BASE + r'\baseline\ios-on-rmx3366-exp-v1'
FL = FLDIR + r'\fb_libusb.py'
PY = sys.executable
LOADER = W + r'\loader-ufs15.img'
SYS = BASE + r'\baseline\system.apfs'
TAG = sys.argv[1] if len(sys.argv) > 1 else 'b2'
PAY = W + (r'\itn-wifi-bt-persist.bin' if TAG == 'bt1' else r'\itn-wifi-persist.bin')
LIVE = W + ('\\wifi_persist_' + TAG + '_live.txt')
END = W + ('\\wifi_persist_' + TAG + '_end.txt')


def run(args, timeout=700, cwd=FLDIR):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()


def pids():
    code = ("import usb.core, usb.backend.libusb1; "
            "b=usb.backend.libusb1.get_backend(find_library=lambda x: r'" + FLDIR + "\\libusb-1.0.dll'); "
            "print(','.join(hex(x.idProduct) for x in usb.core.find(find_all=True, backend=b) if x.idVendor==0x18D1))")
    return run([PY, '-c', code], timeout=20)[1].lower()


def report(path, tag):
    if not os.path.exists(path):
        print('[%s] missing log' % tag, flush=True)
        return
    txt = open(path, 'rb').read().decode('utf-8', 'replace')
    keys = ('wifi:', 'bt:', 'var_store:', 'returned ', 'UNCLEAN', 'loader_return', 'the run is about to end')
    n = 0
    for ln in txt.splitlines():
        s = ln.strip()
        if any(k in s for k in keys):
            if 'wifi: 15:' in s and not any(x in s for x in ('THE RADIO', 'supplies', 'normal startup', 'UNCLEAN', 'address', 'fw/')):
                continue
            print('[%s] %s' % (tag, s[:240]), flush=True)
            n += 1
    print('[%s] %d key lines, %d bytes' % (tag, n, len(txt)), flush=True)


assert '0x4ee0' in pids(), 'phone not in xnuloader: ' + pids()
print('full flash (system + wifi-persist payload)...', flush=True)
rc, out = run([PY, FL, 'flash', LOADER, SYS, PAY], timeout=700)
print('flash rc', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit(1)

t0 = time.time()
# grab live kernel log while Wi-Fi is up
while time.time() - t0 < 55:
    time.sleep(5)
print('grabbing live kernel log at t=%.0fs' % (time.time() - t0), flush=True)
rc, out = run([PY, FL, 'log', LIVE], timeout=120)
print('live log rc', rc, out[-120:], flush=True)
report(LIVE, 'LIVE')

# wait for natural loader_return_after=120 expiry
while time.time() - t0 < 220:
    rc, out = run([PY, FL, 'getvar', 'result'], timeout=25)
    if 'running' not in out and rc == 0:
        print('run ended at t=%.0fs: %s' % (time.time() - t0, out.strip()), flush=True)
        break
    time.sleep(5)

time.sleep(2)
rc, out = run([PY, FL, 'log', END], timeout=120)
print('end log rc', rc, out[-120:], flush=True)
report(END, 'END')
