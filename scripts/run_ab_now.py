import struct, sys, time

W = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
sys.path.insert(0, W)
import run_compact_ab as rcab

fbmod = rcab.fbmod
MASK64 = (1 << 64) - 1


def main():
    rcab.LOG = W + r'/ab_now.log'
    open(rcab.LOG, 'w').write('ab_now start\n')
    fb = None
    for attempt in range(10):
        try:
            cand = fbmod.open_fastboot(0x4EE0, tries=3, delay=1.5)
            r = cand.cmd('getvar:product', timeout=8000)
            if r.startswith('OKAY') and 'xnuloader' in r:
                fb = cand
                break
            try:
                fbmod.usb.util.dispose_resources(cand.dev)
            except Exception:
                pass
        except Exception as e:
            rcab.log(f'probe attempt {attempt}: {type(e).__name__}')
        time.sleep(2)
    if fb is None:
        rcab.log('loader not responsive')
        return 2

    try:
        # default no-arg snapshot gives exact runtime slide in header +8
        r = fb.cmd('oem screenshot', timeout=60000)
        rcab.log(f'default oem screenshot -> {r}')
        p_def = W + '/abnow_def.bin'
        rcab.do_read_stream(fb, p_def)
        b = open(p_def, 'rb').read()
        slide = struct.unpack_from('<Q', b, 8)[0]
        if slide & (1 << 63):
            slide -= (1 << 64)
        rt_base = (0xa1000000 + slide) & MASK64
        rcab.log(f'from default slide: rt_base={rt_base:#x} magic={b[:8]!r} last_result={b[0x30:0x70].split(chr(0).encode())[0]!r}')

        # verify MZ at rt_base via <args>
        hp = W + '/abnow_mz.bin'
        rcab.peek_va(fb, rt_base, 64, hp)
        mh = open(hp, 'rb').read()
        rcab.log(f'MZ probe at rt_base: {mh[:8].hex()}')
        if mh[:2] != b'MZ':
            raise RuntimeError('rt_base does not have MZ header')

        log_buf_va = (rcab.LINK_LOG_BUF + slide) & MASK64
        out_buf_va = (rcab.LINK_OUT_BUF + slide) & MASK64
        last_res_va = (rcab.LINK_LAST_RES + slide) & MASK64
        rcab.log(f'log_buf_va={log_buf_va:#x} out_buf_va={out_buf_va:#x}')

        rcab.log('=== PHASE A: fixed step 3 ===')
        ok = rcab.do_full_flash(fb, rcab.PAY3)
        rcab.log(f'Phase A flash ok={ok}')
        if ok:
            time.sleep(12)
            rcab.dump_loader_log(fb, log_buf_va, last_res_va, 'a12')
            time.sleep(8)
            rcab.dump_loader_log(fb, log_buf_va, last_res_va, 'a20')
            try:
                r = fb.cmd('oem stop', timeout=30000)
                rcab.log(f'Phase A oem stop -> {r}')
            except Exception as e:
                rcab.log(f'Phase A oem stop err: {type(e).__name__} {e}')
            time.sleep(12)
            try:
                rcab.dump_out_buf_kernel_log(fb, out_buf_va, 'A')
            except Exception as e:
                rcab.log(f'out_buf A err: {type(e).__name__} {e}')

        r = fb.cmd('getvar:product', timeout=10000)
        rcab.log(f'pre-B getvar -> {r}')
        if r.startswith('OKAY'):
            rcab.log('=== PHASE B: fixed step 4 doorbell ===')
            ok = rcab.do_full_flash(fb, rcab.PAY4)
            rcab.log(f'Phase B flash ok={ok}')
            for tag, w in (('b4', 4), ('b10', 6), ('b18', 8)):
                time.sleep(w)
                try:
                    rcab.dump_loader_log(fb, log_buf_va, last_res_va, tag)
                except Exception as e:
                    rcab.log(f'{tag} dump err (possible reset): {type(e).__name__} {e}')
                    break
            try:
                rcab.dump_out_buf_kernel_log(fb, out_buf_va, 'B')
            except Exception as e:
                rcab.log(f'out_buf B err: {type(e).__name__} {e}')
    finally:
        try:
            fbmod.usb.util.dispose_resources(fb.dev)
        except Exception:
            pass
    rcab.log('ab_now finished')
    return 0


if __name__ == '__main__':
    sys.exit(main())
