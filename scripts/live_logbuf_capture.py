import importlib.util, re, struct, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FL = BASE + r'/baseline/ios-on-rmx3366-exp-v1/fb_libusb.py'
spec = importlib.util.spec_from_file_location('fbmod', FL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
sys.path.insert(0, W)
from dbg_client import stage_and_upload

# 1) warm-up + baseline default snapshot to get slide and current log_buf VA
p0 = W + '/llc_base.bin'
stage_and_upload('oem screenshot', p0)
b0 = open(p0, 'rb').read()
slide = struct.unpack_from('<Q', b0, 8)[0]
lbuf_va = 0xa1017250 + slide
last_res_va = 0xa1011040 + slide
print(f'loader slide={slide:#x} log_buf VA={lbuf_va:#x} last_result VA={last_res_va:#x}', flush=True)

# 2) upload payload via fresh handle
pay = open(W + r'/itn-peek-step3.bin', 'rb').read()
fb = m.open_fastboot(0x4EE0, tries=4, delay=1)
fb.cmd('getvar:product', timeout=10000)
fb.download(pay)
print('payload downloaded', flush=True)

# 3) fire oem run non-blockingly, read its immediate OKAY, wait, then read live log_buf & last_result
t0 = time.time()
fb.ep_out.write(b'oem run', timeout=10000)
r_run = fb._read_reply(timeout=8000)
print(f't+{time.time()-t0:.2f}s oem run initial reply: {r_run!r}', flush=True)

time.sleep(1.8)  # ~2.0s into run, well before 6.1s disconnect
try:
    cmd = f'oem screenshot {lbuf_va:x} 60000'.encode()
    print(f't+{time.time()-t0:.2f}s sending live log_buf read ({len(cmd)}B)', flush=True)
    fb.ep_out.write(cmd, timeout=8000)
    r1 = fb._read_reply(timeout=5000)
    print('live read reply 1:', r1, flush=True)
    # read staged data via upload
    out_live = W + '/llc_live_logbuf.bin'
    fb.read_stream('upload', out_live, timeout=20000)
    raw = open(out_live, 'rb').read()
    # extract printable text from log_buf block
    txt = raw.decode('latin1', 'replace')
    # find where NUL runs start (log_buf is C text buffer with NUL padding)
    end = txt.find('\x00\x00\x00\x00')
    clean = txt[:end if end > 0 else len(txt)]
    open(W + '/llc_live_logbuf.txt', 'w', encoding='utf-8').write(clean)
    print(f't+{time.time()-t0:.2f}s LIVE LOADER LOG captured ({len(clean)} chars):', flush=True)
    print(clean[-5000:], flush=True)
except Exception as e:
    print(f't+{time.time()-t0:.2f}s live capture failed: {type(e).__name__}: {e}', flush=True)
try:
    m.usb.util.dispose_resources(fb.dev)
except Exception:
    pass
