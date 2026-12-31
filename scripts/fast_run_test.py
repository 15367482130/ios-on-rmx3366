import importlib.util, os, struct, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FL = BASE + r'/baseline/ios-on-rmx3366-exp-v1/fb_libusb.py'
spec = importlib.util.spec_from_file_location('fbmod', FL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
sys.path.insert(0, W)
from dbg_client import stage_and_upload

pay_name = sys.argv[1]
tag = sys.argv[2]
pay_path = os.path.join(W, pay_name)
out_prefix = os.path.join(W, f'frt_{tag}')


def parse(path):
    b = open(path, 'rb').read()
    if b[:8] != b'HKOSVA01':
        return 'BAD MAGIC', '', ''
    llen = struct.unpack_from('<Q', b, 0x10)[0]
    lr = b[0x30:0x70].split(b'\0')[0].decode('latin1', 'replace')
    txt = b[0x10000:0x10000 + min(llen, 0xff000)].decode('utf-8', 'replace')
    return f'last_result={lr!r} log_len={llen}', lr, txt


# Baseline warm-up snapshot (getvar warm-up inside stage_and_upload)
p0 = out_prefix + '_before.bin'
try:
    stage_and_upload('oem screenshot', p0)
    s, lr, txt = parse(p0)
    print('BEFORE:', s, flush=True)
except Exception as e:
    print('BEFORE snapshot failed:', type(e).__name__, e, flush=True)

pay = open(pay_path, 'rb').read()
fb = m.open_fastboot(0x4EE0, tries=4, delay=1.5)
try:
    print('warm getvar:', fb.cmd('getvar:product', timeout=10000), flush=True)
    t0 = time.time()
    fb.download(pay)
    print(f'payload downloaded in {time.time()-t0:.1f}s', flush=True)
    r = fb.cmd('oem run', timeout=30000)
    print('oem run reply:', repr(r), flush=True)
except Exception as e:
    print('run stage error:', type(e).__name__, e, flush=True)
finally:
    try:
        m.usb.util.dispose_resources(fb.dev)
    except Exception:
        pass

for st, wait in (('p5', 5), ('p15', 10), ('p30', 15), ('p45', 15)):
    time.sleep(wait)
    p = out_prefix + f'_{st}.bin'
    try:
        stage_and_upload('oem screenshot', p)
        s, lr, txt = parse(p)
        print(f'=== {st}: {s} ===', flush=True)
        lines = txt.splitlines()
        idx = 0
        for i, ln in enumerate(lines):
            if 'XNULOADER run' in ln:
                idx = i
        for ln in lines[idx:idx + 60]:
            print('  LD:', ln[:220], flush=True)
        if len(lines) - idx > 60:
            print('  ... tail ...', flush=True)
            for ln in lines[-15:]:
                print('  LD:', ln[:220], flush=True)
        open(p + '.log.txt', 'w', encoding='utf-8').write(txt)
    except Exception as e:
        print(f'{st} snapshot error: {type(e).__name__}: {e}', flush=True)
        break
