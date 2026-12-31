import re, struct, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
sys.path.insert(0, W)
from dbg_client import stage_and_upload, fbmod, clear_eps

MASK64 = (1 << 64) - 1
p0 = W + '/lc3_base.bin'
stage_and_upload('oem screenshot', p0)
b0 = open(p0, 'rb').read()
slide = struct.unpack_from('<Q', b0, 8)[0]
lbuf_va = (0xa1017250 + slide) & MASK64
lr_va = (0xa1011040 + slide) & MASK64
print(f'slide signed={slide - (1<<64)} log_buf VA={lbuf_va:#x} last_result VA={lr_va:#x}', flush=True)

pay = open(W + r'/itn-peek-step3.bin', 'rb').read()
fb = fbmod.open_fastboot(0x4EE0, tries=4, delay=1.2)
clear_eps(fb)
print('warm getvar:', fb.cmd('getvar:product', timeout=8000), flush=True)
fb.download(pay)
print('payload downloaded, sending oem run raw...', flush=True)

t0 = time.time()
fb.ep_out.write(b'oem run', timeout=5000)
# Do NOT block waiting for oem run's reply; read what comes on ep_in together with our snapshot replies.
captured = bytearray()


def pump_ep_in(duration_s):
    end = time.time() + duration_s
    while time.time() < end:
        try:
            chunk = fb.ep_in.read(65536, timeout=max(100, int((end - time.time()) * 1000)))
            if chunk:
                captured.extend(bytes(chunk))
                print(f't+{time.time()-t0:.2f}s ep_in got {len(chunk)}B head={bytes(chunk[:40])!r}', flush=True)
        except Exception as e:
            # timeout or pipe error
            pass


# poll log_buf at ~1.2s, 2.5s, 4.0s by injecting commands; collect all incoming bytes
for target_t in (1.2, 2.5, 4.0):
    dt = target_t - (time.time() - t0)
    if dt > 0:
        pump_ep_in(dt)
    if time.time() - t0 > 5.5:
        break
    try:
        cmd = f'oem screenshot {lbuf_va:x} 40000'.encode()
        fb.ep_out.write(cmd, timeout=2000)
        # pump for replies containing the upload DATA header or just raw chunks
        pump_ep_in(0.4)
        # try sending upload after our screenshot (regardless; FIFO preserves order)
        fb.ep_out.write(b'upload', timeout=2000)
        pump_ep_in(0.6)
        # write what we have so far to file for offline forensic carving
        open(W + f'/lc3_raw_{target_t:.1f}.bin', 'wb').write(bytes(captured))
        print(f't+{time.time()-t0:.2f}s total captured bytes so far: {len(captured)}', flush=True)
        # extract text strings >= 8 from newly captured
        strs = [m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{10,}', bytes(captured))]
        for s in strs[-35:]:
            print('   STR:', s[:180], flush=True)
    except Exception as e:
        print(f't+{time.time()-t0:.2f}s capture err: {type(e).__name__}: {e}', flush=True)
        open(W + f'/lc3_raw_err_{target_t:.1f}.bin', 'wb').write(bytes(captured))
        break

try:
    fbmod.usb.util.dispose_resources(fb.dev)
except Exception:
    pass
