import os, re, struct, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
DBG_LOADER_IMG = W + r'/loader-peek.img'  # compact v2 (<args> support, SizeOfImage 0x972000)
PAY4 = W + r'/itn-peek-step4.bin'
PY = sys.executable
LOG = W + r'/forensics.log'


def log(m):
    s = f'{time.strftime("%H:%M:%S")} {m}'
    print(s, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(s + '\n')


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def va_read(pa, size, out_path):
    rc, out = run([PY, W + r'/va_read.py', f'{pa:x}', f'{size:x}', out_path], timeout=150)
    if rc != 0 or not os.path.exists(out_path):
        log(f'va_read {pa:#x} failed: {out[-200:]}')
        return None
    return open(out_path, 'rb').read()


def main():
    open(LOG, 'w').write('forensics start\n')
    # 1) flash compact <args> debugger loader from ABL D00D and cold-enter via reboot recovery
    rc, out = run([FB, 'flash', 'recovery', DBG_LOADER_IMG], timeout=90)
    log(f'flash recovery dbg loader rc={rc} {out[-120:]}')
    if rc != 0:
        return 3
    run([FB, 'reboot', 'recovery'], timeout=30)

    t0 = time.time()
    up = False
    while time.time() - t0 < 150:
        rc, out = run([PY, FL, 'getvar', 'product'], timeout=35, cwd=FLDIR)
        if rc == 0 and 'xnuloader' in out:
            up = True
            log(f'debugger xnuloader up in {time.time()-t0:.1f}s')
            break
        time.sleep(3)
    if not up:
        return 4

    # 2) pure standard flash + oem run, NO oem screenshot hook calls before run
    rc, out = run([PY, FL, 'flash', DBG_LOADER_IMG, '../system.apfs', PAY4], timeout=700, cwd=FLDIR)
    with open(W + '/forensics_flash_out.txt', 'w') as f:
        f.write(out)
    log(f'step4 flash rc={rc} tail={out[-200:]}')

    # 3) wait 30s for reset + auto-reboot into recovery loader to settle
    time.sleep(30)
    t0 = time.time()
    ready = False
    while time.time() - t0 < 120:
        rc, out = run([PY, FL, 'getvar', 'result'], timeout=30, cwd=FLDIR)
        log(f'poll getvar:result -> {out.strip()[-80:]}')
        if rc == 0 and 'OKAYidle' in out:
            ready = True
            break
        time.sleep(3)
    if not ready:
        log('did not reach idle fresh loader; trying va_read anyway if reachable')

    # 4) read mailbox at physical 0xa3f7f000
    mb = va_read(0xa3f7f000, 128, W + '/forensic_mb.bin')
    log_pa = 0
    if mb:
        q = struct.unpack('<16Q', mb)
        log(f'mailbox qwords: {[hex(x) for x in q[:8]]}')
        with open(LOG, 'a') as f:
            f.write(f'mailbox = {[hex(x) for x in q]}\n')
        if mb[:8] == b'HKSPTR01' and 0x80000000 < q[1] < 0x400000000:
            log_pa = q[1]
            log(f'found HKSPTR01 mailbox! _loader_log PA = {log_pa:#x}, len_pa={q[2]:#x}, list_pa={q[5]:#x}, IE={q[6]:#x}')

    # 5) read _loader_log physical region (2 MB in 2 chunks of 1 MB) from mailbox PA or known 0x203ca8cb0
    for base_pa in ([log_pa] if log_pa else []) + [0x203ca8cb0]:
        try:
            c1 = va_read(base_pa, 0x100000, W + '/forensic_ll_1.bin')
            c2 = va_read(base_pa + 0x100000, 0x100000, W + '/forensic_ll_2.bin')
            if not c1 or not c2:
                continue
            buf = c1 + c2
            outp = W + f'/forensic_ll_{base_pa:x}.bin'
            open(outp, 'wb').write(buf)
            nz = sum(1 for x in buf if x)
            log(f'_loader_log read from {base_pa:#x}: nonzero={nz}/{len(buf)}')
            # find strings and print UFS / R0 lines
            txt = buf.decode('latin1', 'replace')
            kls = []
            for ln in txt.split('\n'):
                pr = sum(1 for c in ln if 32 <= ord(c) < 127)
                if len(ln) >= 6 and pr / len(ln) > 0.85 and any(k in ln.lower() for k in ('ufs', 'native', 'ring', 'r0', 'pre-ring', 'utrd', 'var_store', 'darwin')):
                    kls.append(ln)
            log(f'matched kernel log lines from DDR: {len(kls)}')
            for ln in kls[:100]:
                log('  DDR: ' + ln[:230])
            r0s = [m.start() for m in re.finditer(rb'\[R0\]', buf)]
            log(f'R0 markers found: {len(r0s)}')
            if r0s:
                tail = bytes(buf[r0s[-1]:r0s[-1] + 200])
                letters = re.findall(rb'([A-Z]) ', tail)
                log(f'POST-DOORBELL SURVIVAL: {len(letters)} ticks (~{len(letters)*0.2:.1f}s), tail={tail[:80]!r}')
            if nz > 1000:
                break
        except Exception as e:
            log(f'DDR read from {base_pa:#x} err: {type(e).__name__} {e}')
    log('forensics script done')
    return 0


if __name__ == '__main__':
    sys.exit(main())
