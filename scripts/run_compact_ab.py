import importlib.util, os, re, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FL = BASE + r'/baseline/ios-on-rmx3366-exp-v1/fb_libusb.py'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
IMG = W + r'/loader-peek.img'
PAY3 = W + r'/itn-peek-step3.bin'
PAY4 = W + r'/itn-peek-step4.bin'
SYS_APFS = BASE + r'/baseline/system.apfs'
LOG = W + r'/compact_ab.log'

spec = importlib.util.spec_from_file_location('fbmod', FL)
fbmod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fbmod)

LINK_LOG_BUF = 0xa1017250
LINK_OUT_BUF = 0xa101f300
LINK_LAST_RES = 0xa1011040


def log(m):
    s = f'{time.strftime("%H:%M:%S")} {m}'
    print(s, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(s + '\n')


def clear_eps(fb):
    for ep in (getattr(fb, 'ep_out', None), getattr(fb, 'ep_in', None)):
        if ep is not None:
            try:
                ep.clear_halt()
            except Exception:
                pass


def do_read_stream(fb, out_path):
    fb.ep_out.write('upload', timeout=15000)
    head = fb._read_reply(timeout=60000)
    if not head.startswith('DATA'):
        raise RuntimeError(f'upload header -> {head!r}')
    total = int(head[4:].strip(), 16)
    got = 0
    with open(out_path, 'wb') as f:
        while got < total:
            chunk = fb.ep_in.read(min(65536, total - got), timeout=60000)
            if not chunk:
                raise RuntimeError(f'short stream at {got}/{total}')
            f.write(bytes(chunk))
            got += len(chunk)
    # drain trailing OKAY from upload handler
    tail = fb._read_reply(timeout=30000)
    if tail != 'OKAY':
        log(f'warning upload trailing reply {tail!r}')
    return total


def peek_va(fb, va, size, out_path):
    r = fb.cmd(f'oem screenshot {va:x} {size:x}', timeout=60000)
    if not r.startswith('OKAY'):
        raise RuntimeError(f'peek cmd refused: {r!r}')
    return do_read_stream(fb, out_path)


def do_full_flash(fb, pay_path):
    sys_src = fbmod.resolve_image(SYS_APFS)
    pay_src = fbmod.resolve_image(pay_path)
    r = fb.cmd('oem ramdisk', timeout=15000)
    log(f'oem ramdisk -> {r}')
    if not r.startswith('OKAY'):
        return False
    fb.download(fbmod.open_image(sys_src))
    if isinstance(sys_src, fbmod.ImageSource):
        sys_src.close()
    fb.download(fbmod.open_image(pay_src))
    if isinstance(pay_src, fbmod.ImageSource):
        pay_src.close()
    r = fb.cmd('oem run', timeout=30000)
    log(f'oem run -> {r}')
    return r.startswith('OKAY')


def dump_loader_log(fb, log_buf_va, last_res_va, tag):
    lr_path = W + f'/clab_lr_{tag}.bin'
    peek_va(fb, last_res_va, 64, lr_path)
    lr = open(lr_path, 'rb').read().split(b'\0')[0].decode('latin1', 'replace')
    lb_path = W + f'/clab_lb_{tag}.bin'
    peek_va(fb, log_buf_va, 0x80000, lb_path)  # 512 KB
    raw = open(lb_path, 'rb').read()
    end = raw.find(b'\x00\x00\x00\x00')
    if end > 0:
        raw = raw[:end]
    txt = raw.decode('utf-8', 'replace')
    with open(W + f'/clab_lb_{tag}.txt', 'w', encoding='utf-8') as f:
        f.write(txt)
    log(f'[{tag}] last_result={lr!r} log_chars={len(txt)}')
    lines = txt.splitlines()
    idx = 0
    for i, ln in enumerate(lines):
        if 'XNULOADER run' in ln:
            idx = i
    for ln in lines[idx:idx + 90]:
        log('  LD: ' + ln[:220])
    if len(lines) - idx > 90:
        log('  ... tail ...')
        for ln in lines[-15:]:
            log('  LD: ' + ln[:220])
    return lr, txt


def dump_out_buf_kernel_log(fb, out_buf_va, tag):
    # out_buf is 2MB composed log; read in 2 chunks of 1MB via same handle
    chunks = []
    for i in range(2):
        p = W + f'/clab_outbuf_{tag}_{i}.bin'
        peek_va(fb, out_buf_va + i * 0x100000, 0x100000, p)
        chunks.append(open(p, 'rb').read())
    full = b''.join(chunks)
    open(W + f'/clab_outbuf_{tag}.raw', 'wb').write(full)
    txt = full.decode('utf-8', 'replace')
    open(W + f'/clab_outbuf_{tag}.txt', 'w', encoding='utf-8').write(txt)
    log(f'[{tag}] out_buf dump len={len(txt)} has_KERNEL_LOG={"KERNEL LOG" in txt} has_XNULOADER={"XNULOADER" in txt}')
    klines = [ln for ln in txt.splitlines() if any(k in ln.lower() for k in ('ufs', 'native', 'diag', 'var_store', 'darwin', 'panic', 'writes into'))]
    log(f'[{tag}] UFS/native-related lines in out_buf: {len(klines)}')
    for ln in klines[:120]:
        log('  U: ' + ln[:240])
    if len(klines) > 120:
        log('  ... last 40 ...')
        for ln in klines[-40:]:
            log('  U: ' + ln[:240])


def main():
    open(LOG, 'w').write('compact_ab start\n')
    import subprocess

    def run(args, timeout=120):
        try:
            r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
            return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
        except Exception as e:
            return 1, str(e)

    rc, out = run([FB, 'flash', 'recovery', IMG], timeout=90)
    log(f'fastboot flash recovery rc={rc} {out[-160:]}')
    if rc != 0:
        return 3
    run([FB, 'reboot', 'recovery'], timeout=30)

    fb = None
    t0 = time.time()
    while time.time() - t0 < 150:
        try:
            fb = fbmod.open_fastboot(0x4EE0, tries=2, delay=1.5)
            r = fb.cmd('getvar:product', timeout=8000)
            if r.startswith('OKAY') and 'xnuloader' in r:
                log(f'loader up in {time.time()-t0:.1f}s')
                break
        except Exception as e:
            pass
        if fb is not None:
            try:
                fbmod.usb.util.dispose_resources(fb.dev)
            except Exception:
                pass
        fb = None
        time.sleep(3)
    if fb is None:
        log('loader did not come up')
        return 4

    # find runtime base: try known base 0x98c92000, verify MZ
    hdr_p = W + '/clab_hdr.bin'
    rt_base = None
    for cand in (0x98c92000,):
        peek_va(fb, cand, 64, hdr_p)
        h = open(hdr_p, 'rb').read()
        if h[:2] == b'MZ':
            rt_base = cand
            break
    if rt_base is None:
        # scan common range for MZ via 64B probes? fallback: use out_buf pointer or log_buf scan not needed, report
        log('runtime MZ base not found at 0x98c92000')
        return 5
    slide = rt_base - 0xa1000000
    log_buf_va = (LINK_LOG_BUF + slide) & ((1 << 64) - 1)
    out_buf_va = (LINK_OUT_BUF + slide) & ((1 << 64) - 1)
    last_res_va = (LINK_LAST_RES + slide) & ((1 << 64) - 1)
    log(f'rt_base={rt_base:#x} log_buf_va={log_buf_va:#x} out_buf_va={out_buf_va:#x}')

    try:
        log('=== PHASE A: step 3 ===')
        ok = do_full_flash(fb, PAY3)
        log(f'Phase A flash ok={ok}')
        time.sleep(12)
        dump_loader_log(fb, log_buf_va, last_res_va, 'a12')
        time.sleep(8)
        dump_loader_log(fb, log_buf_va, last_res_va, 'a20')

        r = fb.cmd('oem stop', timeout=30000)
        log(f'Phase A oem stop -> {r}')
        time.sleep(12)
        try:
            dump_out_buf_kernel_log(fb, out_buf_va, 'A')
        except Exception as e:
            log(f'dump out_buf A err: {type(e).__name__} {e}')

        r = fb.cmd('getvar:product', timeout=10000)
        log(f'pre-B getvar -> {r}')
        if not r.startswith('OKAY'):
            log('loader unhealthy after A; stopping before B')
            return 6

        log('=== PHASE B: step 4 doorbell ===')
        ok = do_full_flash(fb, PAY4)
        log(f'Phase B flash ok={ok}')
        for tag, w in (('b4', 4), ('b10', 6), ('b18', 8)):
            time.sleep(w)
            try:
                dump_loader_log(fb, log_buf_va, last_res_va, tag)
            except Exception as e:
                log(f'{tag} dump err (possible reset): {type(e).__name__} {e}')
                break
        # try out_buf if still alive
        try:
            dump_out_buf_kernel_log(fb, out_buf_va, 'B')
        except Exception as e:
            log(f'dump out_buf B err: {type(e).__name__} {e}')
    finally:
        try:
            fbmod.usb.util.dispose_resources(fb.dev)
        except Exception:
            pass
    log('compact_ab completed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
