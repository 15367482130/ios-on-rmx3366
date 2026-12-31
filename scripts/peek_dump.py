import importlib.util, sys, time

FL = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline/ios-on-rmx3366-exp-v1/fb_libusb.py'
spec = importlib.util.spec_from_file_location('fbmod', FL)
fbmod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fbmod)


def main():
    out = sys.argv[1]
    tries = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    fb = None
    for i in range(tries):
        try:
            fb = fbmod.open_fastboot(0x4EE0, tries=3, delay=1.5)
            r = fb.cmd('oem screenshot', timeout=90000)
            print('oem screenshot ->', r, flush=True)
            if not r.startswith('OKAY'):
                raise RuntimeError(f'screenshot refused: {r}')
            # fb_libusb.read_stream now drains the trailing OKAY itself.
            fb.read_stream('upload', out, timeout=120000)
            # Roundtrip health check: prove command/response channel is back in sync
            # BEFORE returning, so callers never send `oem stop` onto a desynced queue.
            sync_ok = False
            for k in range(3):
                try:
                    gr = fb.cmd('getvar:product', timeout=8000)
                    print('post-upload sync getvar ->', repr(gr), flush=True)
                    if gr.startswith('OKAY'):
                        sync_ok = True
                        break
                except Exception as ge:
                    print(f'post-upload sync try {k+1} failed: {type(ge).__name__}', flush=True)
            if not sync_ok:
                try:
                    fbmod.usb.util.dispose_resources(fb.dev)
                except Exception:
                    pass
                raise RuntimeError('command channel not in sync after snapshot upload')
            import os
            print(f'wrote {out} ({os.path.getsize(out)} bytes)', flush=True)
            try:
                fbmod.usb.util.dispose_resources(fb.dev)
            except Exception:
                pass
            return 0
        except Exception as e:
            print(f'peek attempt {i+1} failed: {type(e).__name__}: {e}', flush=True)
            if fb is not None:
                try:
                    fbmod.usb.util.dispose_resources(fb.dev)
                except Exception:
                    pass
            fb = None
            time.sleep(3)
    return 1


if __name__ == '__main__':
    sys.exit(main())
