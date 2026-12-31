import importlib.util, os, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
FL = os.path.join(BASE, 'baseline', 'ios-on-rmx3366-exp-v1', 'fb_libusb.py')
spec = importlib.util.spec_from_file_location('fbmod', FL)
fbmod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fbmod)


def clear_eps(fb):
    for ep in (getattr(fb, 'ep_out', None), getattr(fb, 'ep_in', None)):
        if ep is not None:
            try:
                ep.clear_halt()
            except Exception:
                pass


def stage_and_upload(cmd_str, out_path, retries=4):
    last_err = None
    for attempt in range(1, retries + 1):
        fb = None
        try:
            fb = fbmod.open_fastboot(0x4EE0, tries=4, delay=1.2)
            clear_eps(fb)
            w = fb.cmd('getvar:product', timeout=8000)
            if not w.startswith('OKAY'):
                raise RuntimeError(f'warm getvar -> {w!r}')
            r = fb.cmd(cmd_str, timeout=60000)
            if not r.startswith('OKAY'):
                raise RuntimeError(f'{cmd_str} -> {r!r}')
            fb.read_stream('upload', out_path, timeout=90000)
            gr = fb.cmd('getvar:product', timeout=8000)
            print(f'post-upload sync getvar: {gr!r}', flush=True)
            if gr.startswith('OKAY'):
                return True
            raise RuntimeError(f'post-upload getvar -> {gr!r}')
        except Exception as e:
            last_err = e
            print(f'stage_and_upload try {attempt} failed: {type(e).__name__}: {e}', flush=True)
            if fb is not None:
                clear_eps(fb)
        finally:
            if fb is not None:
                try:
                    fbmod.usb.util.dispose_resources(fb.dev)
                except Exception:
                    pass
        time.sleep(1.5)
    raise RuntimeError(f'stage_and_upload failed after {retries} tries: {last_err}')


def u64(b, o):
    import struct
    return struct.unpack_from('<Q', b, o)[0]


def parse_default(path):
    b = open(path, 'rb').read()
    print(f'file size {len(b)}, magic {b[:8]!r}')
    if b[:8] != b'HKOSVA01':
        print('unexpected magic')
        return
    slide = u64(b, 8)
    llen = u64(b, 0x10)
    sd = u64(b, 0x18)
    sl = u64(b, 0x20)
    lr = b[0x30:0x70].split(b'\0')[0].decode('latin1', 'replace')
    print(f'slide={slide:#x} log_len={llen} last_result={lr!r}')
    lbuf = b[0x10000:0x10000 + min(llen, 0xff000)]
    for line in lbuf.decode('utf-8', 'replace').splitlines()[:80]:
        print('  L:', line)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, 'work', 'dbg_default.bin')
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'oem screenshot'
    ok = stage_and_upload(cmd, out)
    print('stage_and_upload ok =', ok)
    if cmd == 'oem screenshot' and os.path.exists(out):
        parse_default(out)
