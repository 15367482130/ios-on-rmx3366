import os, re, struct, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable
IMG = W + r'/loader-peek.img'
PAY3 = W + r'/itn-peek-step3.bin'
PAY4 = W + r'/itn-peek-step4.bin'
MASK64 = (1 << 64) - 1


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def va_read(va, size, out_path):
    # always run in fresh subprocess with built-in warm-up & clear_halt retry
    rc, out = run([PY, W + r'/va_read.py', f'{va:x}', f'{size:x}', out_path], timeout=120)
    if rc != 0 or not os.path.exists(out_path):
        return None
    return open(out_path, 'rb').read()


def read_state(tag):
    """Read loader log_buf and last_result via clean small <args> VA reads. Returns dict."""
    res = {'tag': tag}
    # read a 2KB slice around 0xa1017000 to get log_len and log_buf start? Easier: compute VA via known base:
    # loader base = 0x98c92000 has been constant; get last_result & log_buf via signed offset from link VA:
    # We compute runtime VA directly: last_result link 0xa1011040, log_buf link 0xa1017250, log_len link 0xa1017248.
    # Get slide via reading image header? Use fixed known image base by reading pointer global or fallback 0x98c92000.
    # Instead, read page at 0xa1017000+slide? Need slide: compute from runtime pointer in log page by scanning 0x98c92000 for 'MZ'.
    return res


def main():
    log = W + r'/clean_ab.log'
    open(log, 'w').write('clean_ab start\n')

    def plog(m):
        line = f'{time.strftime("%H:%M:%S")} {m}'
        print(line, flush=True)
        with open(log, 'a', encoding='utf-8') as f:
            f.write(line + '\n')

    # Step 0: confirm ABL D00D via fastboot getvar or flash recovery directly
    rc, out = run([FB, 'flash', 'recovery', IMG], timeout=90)
    plog(f'fastboot flash recovery rc={rc} {out[-160:]!r}')
    if rc != 0:
        return 3
    run([FB, 'reboot', 'recovery'], timeout=30)

    t0 = time.time()
    up = False
    while time.time() - t0 < 150:
        rc, out = run([PY, FL, 'getvar', 'product'], timeout=30, cwd=FLDIR)
        if rc == 0 and 'xnuloader' in out:
            up = True
            plog(f'loader up in {time.time()-t0:.1f}s')
            break
        time.sleep(3)
    if not up:
        return 4

    # Determine runtime slide robustly via reading pointer at last_result? Use known link VA & runtime pointer in .data.
    # Simpler: use a small VA read of a candidate log_buf VA (base 0x98c92000 + 0x17250); verify text starts with '== XNULOADER'.
    base_candidates = [0x98c92000]
    # find candidate by reading 16B at 0x98c92000 -> should be MZ
    hdr = va_read(0x98c92000, 64, W + '/cand_hdr.bin')
    if not hdr or hdr[:2] != b'MZ':
        plog(f'candidate base 0x98c92000 MZ check failed: {hdr[:16] if hdr else None}')
        return 5
    rt_base = 0x98c92000
    slide = rt_base - 0xa1000000
    log_len_va = 0xa1017248 + slide
    log_buf_va = 0xa1017250 + slide
    last_res_va = 0xa1011040 + slide
    plog(f'runtime loader base={rt_base:#x} log_buf_va={log_buf_va:#x}')

    def sample(tag):
        lr_b = va_read(last_res_va, 64, W + f'/lr_{tag}.bin')
        lr = lr_b.split(b'\0')[0].decode('latin1', 'replace') if lr_b else 'ERR'
        lb = va_read(log_buf_va, 0x30000, W + f'/lb_{tag}.bin')
        txt = lb.decode('latin1', 'replace') if lb else ''
        if txt:
            e = txt.find('\x00\x00')
            if e > 0:
                txt = txt[:e]
        with open(W + f'/lb_{tag}.txt', 'w', encoding='utf-8') as f:
            f.write(txt)
        plog(f'[{tag}] last_result={lr!r} log_chars={len(txt)}')
        lines = txt.splitlines()
        # print lines after last XNULOADER run or tail
        idx = 0
        for i, ln in enumerate(lines):
            if 'XNULOADER run' in ln:
                idx = i
        for ln in lines[idx:idx + 70]:
            plog(f'   LD: {ln[:200]}')
        if len(lines) - idx > 70:
            plog('   ... tail ...')
            for ln in lines[-10:]:
                plog(f'   LD: {ln[:200]}')
        return lr, txt

    # --- Phase A: fixed step 3 ---
    rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY3], timeout=600, cwd=FLDIR)
    plog(f'Phase A flash step3 rc={rc} tail={out[-200:]!r}')
    time.sleep(8)
    try:
        sample('a8')
    except Exception as e:
        plog(f'sample a8 err: {type(e).__name__} {e}')
    time.sleep(8)
    try:
        sample('a16')
    except Exception as e:
        plog(f'sample a16 err: {type(e).__name__} {e}')

    # oem stop to end step 3
    rc, out = run([PY, FL, 'oem', 'stop'], timeout=40, cwd=FLDIR)
    plog(f'Phase A oem stop rc={rc} {out[-120:]!r}')
    time.sleep(10)
    rc, out = run([PY, FL, 'getvar', 'result'], timeout=30, cwd=FLDIR)
    plog(f'post-stop getvar result: {out.strip()[-100:]!r}')

    # --- Phase B: step 4 doorbell (only if loader still responsive) ---
    rc, out = run([PY, FL, 'getvar', 'product'], timeout=30, cwd=FLDIR)
    plog(f'pre-B getvar product rc={rc} out={out.strip()[-100:]!r}')
    if rc == 0 and 'xnuloader' in out:
        rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY4], timeout=600, cwd=FLDIR)
        plog(f'Phase B flash step4 rc={rc} tail={out[-200:]!r}')
        for tag, w in (('b3', 3), ('b10', 7), ('b20', 10)):
            time.sleep(w)
            try:
                sample(tag)
            except Exception as e:
                plog(f'sample {tag} err: {type(e).__name__} {e}')
                break
    plog('clean_ab finished')
    return 0


if __name__ == '__main__':
    sys.exit(main())
