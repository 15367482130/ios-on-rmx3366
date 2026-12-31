import importlib.util, os, struct, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FL = BASE + r'/baseline/ios-on-rmx3366-exp-v1/fb_libusb.py'
spec = importlib.util.spec_from_file_location('fbmod', FL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

sys.path.insert(0, W)
from dbg_client import stage_and_upload


def parse_last_and_log(path):
    b = open(path, 'rb').read()
    if b[:8] != b'HKOSVA01':
        return f'BAD MAGIC {b[:8]!r}', ''
    llen = struct.unpack_from('<Q', b, 0x10)[0]
    lr = b[0x30:0x70].split(b'\0')[0].decode('latin1', 'replace')
    lbuf = b[0x10000:0x10000 + min(llen, 0xff000)]
    txt = lbuf.decode('utf-8', 'replace')
    return f'last_result={lr!r} log_len={llen}', txt


# 1) fresh state default snapshot (no extra commands before it!)
p0 = W + '/fp_before.bin'
stage_and_upload('oem screenshot', p0)
s, txt = parse_last_and_log(p0)
print('BEFORE:', s, flush=True)
print('BEFORE log tail:\n', txt[-1200:], flush=True)

# 2) upload payload only (43MB) via download and run oem run
pay = open(W + r'/itn-peek-step3.bin', 'rb').read()
fb = m.open_fastboot(0x4EE0, tries=3, delay=1)
t0 = time.time()
try:
    r1 = fb.cmd('getvar:product', timeout=8000)
    print('pre getvar:', r1, flush=True)
    fb.download(pay)
    print(f'payload download done in {time.time()-t0:.1f}s', flush=True)
    tr = time.time()
    r = fb.cmd('oem run', timeout=60000)
    print(f'oem run reply = {r!r} (took {time.time()-tr:.2f}s)', flush=True)
except Exception as e:
    print('flash/run exception:', type(e).__name__, e, flush=True)
try:
    m.usb.util.dispose_resources(fb.dev)
except Exception:
    pass

# 3) default snapshots after oem run
for tag, d in (('a', 3), ('b', 15)):
    time.sleep(d)
    p = W + f'/fp_after_{tag}.bin'
    try:
        stage_and_upload('oem screenshot', p)
        s, txt = parse_last_and_log(p)
        print(f'AFTER {tag}:', s, flush=True)
        # print lines with kernel loaded/jumping/ufs/returned/panic/heartbeat or last 1500 chars
        for ln in txt.splitlines():
            if any(k in ln.lower() for k in ('kernel', 'pa ', 'jump', 'ufs', 'panic', 'return', 'run', 'exception', 'abort', 's:', 'ufs:')):
                print('   K:', ln[:220], flush=True)
        print('TAIL RAW:\n', txt[-1500:], flush=True)
    except Exception as e:
        print(f'AFTER {tag} snapshot err:', type(e).__name__, e, flush=True)
        break
