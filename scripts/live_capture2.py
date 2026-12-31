import struct, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
PY = sys.executable
sys.path.insert(0, W)
from dbg_client import stage_and_upload, fbmod, clear_eps

# 1) baseline snapshot -> slide and log_buf VA
p0 = W + '/lc2_base.bin'
stage_and_upload('oem screenshot', p0)
b0 = open(p0, 'rb').read()
slide = struct.unpack_from('<Q', b0, 8)[0]
lbuf_va = 0xa1017250 + slide
lr_va = 0xa1011040 + slide
print(f'baseline slide={slide:#x} log_buf_va={lbuf_va:#x}', flush=True)

# 2) upload payload and start oem run
pay = open(W + r'/itn-peek-step3.bin', 'rb').read()
fb = fbmod.open_fastboot(0x4EE0, tries=4, delay=1.2)
clear_eps(fb)
print('warm getvar:', fb.cmd('getvar:product', timeout=8000), flush=True)
fb.download(pay)
print('payload downloaded', flush=True)

t0 = time.time()
fb.ep_out.write(b'oem run', timeout=10000)
try:
    r_run = fb._read_reply(timeout=6000)
    print(f't+{time.time()-t0:.2f}s initial oem run reply: {r_run!r}', flush=True)
except Exception as e:
    print(f'initial oem run reply err at {time.time()-t0:.2f}s: {type(e).__name__}', flush=True)

# capture live log_buf using same handle while run_kernel is still polling USB
for target_t in (0.8, 2.0, 3.5, 5.0):
    dt = target_t - (time.time() - t0)
    if dt > 0:
        time.sleep(dt)
    try:
        tag = f'{target_t:.1f}s'
        fb.ep_out.write(f'oem screenshot {lbuf_va:x} 20000'.encode(), timeout=3000)
        rr = fb._read_reply(timeout=3000)
        fb.ep_out.write(b'upload', timeout=3000)
        head = fb._read_reply(timeout=3000)
        if not head.startswith('DATA'):
            raise RuntimeError(f'expected DATA got {head!r} (after {rr!r})')
        total = int(head[4:].strip(), 16)
        buf = bytearray()
        while len(buf) < total:
            chunk = fb.ep_in.read(min(65536, total - len(buf)), timeout=3000)
            if not chunk:
                raise RuntimeError('empty chunk')
            buf.extend(bytes(chunk))
        tail = fb._read_reply(timeout=3000)
        txt = bytes(buf).decode('latin1', 'replace')
        end = txt.find('\x00\x00\x00\x00')
        if end > 0:
            txt = txt[:end]
        open(W + f'/lc2_live_{target_t:.1f}.txt', 'w', encoding='utf-8').write(txt)
        print(f'=== LIVE at t+{time.time()-t0:.2f}s ({len(txt)} chars, tail {tail!r}) ===', flush=True)
        print(txt[-1800:], flush=True)
    except Exception as e:
        print(f'live capture at target {target_t}s failed at t+{time.time()-t0:.2f}s: {type(e).__name__}: {e}', flush=True)
        break

try:
    fbmod.usb.util.dispose_resources(fb.dev)
except Exception:
    pass

# 3) if phone reset, wait for auto-recovery and read pram physical region 0xa3f00000 (512KB)
time.sleep(5)
t1 = time.time()
up = False
while time.time() - t1 < 60:
    r = subprocess.run([PY, FL, 'getvar', 'product'], cwd=FLDIR, capture_output=True, text=True, timeout=25)
    if r.returncode == 0 and 'xnuloader' in (r.stdout or ''):
        up = True
        print(f'loader responsive again after {time.time()-t1:.1f}s extra wait', flush=True)
        break
    time.sleep(2)
if up:
    outp = W + '/pram_after_reset.bin'
    stage_and_upload('oem screenshot a3f00000 80000', outp)
    pr = open(outp, 'rb').read()
    nz = sum(1 for x in pr if x)
    print(f'pram after reset: nonzero bytes {nz}/{len(pr)}, first 16B={pr[:16].hex()} magic_le32={struct.unpack_from("<I", pr, 0)[0]:#x}')
    if nz > 0:
        import re
        for m in re.finditer(rb'[\x20-\x7e]{10,}', pr[:0x40000]):
            print('  PRAM STR:', m.group().decode()[:160])
            if m.start() > 0x10000:
                break
