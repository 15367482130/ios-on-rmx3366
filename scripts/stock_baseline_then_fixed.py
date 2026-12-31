import os, subprocess, sys, time

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
W = BASE + r'/work'
FLDIR = BASE + r'/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
STOCK_LOADER = FLDIR + r'/loader-logfix.img'
REL_PAY = FLDIR + r'/itn-exp.bin'
FB = r'C:/Users/79908/Desktop/fastboot工具/platform-tools/fastboot.exe'
PY = sys.executable
SUM = W + r'/stock_test_summary.txt'


def run(args, timeout=120, cwd=None):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def slog(m):
    line = f'{time.strftime("%H:%M:%S")} {m}'
    print(line, flush=True)
    with open(SUM, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def getvar_product():
    return run([PY, FL, 'getvar', 'product'], timeout=40, cwd=FLDIR)


def run_one(name, pay_path, run_wait_s, do_stop=True):
    slog(f'=== {name} ===')
    rc, out = run([PY, FL, 'flash', STOCK_LOADER, '../system.apfs', pay_path], timeout=700, cwd=FLDIR)
    with open(W + f'/stk_{name}_flash.txt', 'w') as f:
        f.write(out)
    slog(f'{name} flash rc={rc} tail={out[-200:]!r}')
    if rc != 0:
        return False
    time.sleep(run_wait_s)
    if do_stop:
        rc, out = run([PY, FL, 'oem', 'stop'], timeout=45, cwd=FLDIR)
        slog(f'{name} oem stop rc={rc} {out[-120:]!r}')
        time.sleep(8)
        lp = W + f'/stk_{name}_log.txt'
        rc, out = run([PY, FL, 'log', lp], timeout=180, cwd=FLDIR)
        slog(f'{name} oem log rc={rc} {out[-150:]!r}')
        if os.path.exists(lp):
            txt = open(lp, 'rb').read().decode('utf-8', 'replace')
            kls = [ln for ln in txt.splitlines() if any(k in ln.lower() for k in ('ufs', 'native', 'diag', 'panic', 'var_store', 'darwin', 'writes into', 'springboard', 'backboard'))]
            slog(f'{name} log chars={len(txt)} matched_lines={len(kls)}')
            with open(W + f'/stk_{name}_matched.txt', 'w', encoding='utf-8') as f:
                f.write('\n'.join(kls))
            for ln in kls[:60]:
                slog('  K: ' + ln[:230])
            if len(kls) > 60:
                for ln in kls[-30:]:
                    slog('  Ktail: ' + ln[:230])
    rc, out = getvar_product()
    alive = rc == 0 and 'xnuloader' in out
    slog(f'{name} post-check getvar product alive={alive} out={out.strip()[-100:]!r}')
    return alive


def main():
    open(SUM, 'w').write('stock baseline test start\n')
    # 1) flash official unmodified stock loader to recovery and boot it cleanly from ABL
    rc, out = run([FB, 'flash', 'recovery', STOCK_LOADER], timeout=90)
    slog(f'fastboot flash recovery STOCK loader rc={rc} {out[-150:]!r}')
    if rc != 0:
        return 3
    run([FB, 'reboot', 'recovery'], timeout=30)

    t0 = time.time()
    up = False
    while time.time() - t0 < 150:
        rc, out = getvar_product()
        if rc == 0 and 'xnuloader' in out:
            up = True
            slog(f'stock xnuloader up after {time.time()-t0:.1f}s')
            break
        time.sleep(3)
    if not up:
        slog('stock xnuloader did not come up')
        return 4

    # 2) known-good official release baseline
    ok = run_one('rel_itnexp', REL_PAY, 25)
    if not ok:
        slog('STOP: official release baseline did not return cleanly / loader not healthy')
        return 5

    # 3) our fixed kernel plain mode (no UFS native flags) -> prove new kernel binary healthy
    ok = run_one('fixed_plain', W + r'/itn-fixed-plain.bin', 25)
    if not ok:
        slog('STOP: fixed plain kernel did not return cleanly')
        return 6

    # 4) fixed kernel UFS step 3 (non-resetting design)
    ok = run_one('fixed_s3', W + r'/itn-peek-step3.bin', 20)
    if not ok:
        slog('STOP: fixed step3 unhealthy; not running step 4')
        return 7

    # 5) fixed kernel UFS step 4 (real doorbell + 2s DDR flush loop)
    rc, out = getvar_product()
    if rc == 0 and 'xnuloader' in out:
        run_one('fixed_s4', W + r'/itn-peek-step4.bin', 18, do_stop=True)
    slog('all steps completed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
