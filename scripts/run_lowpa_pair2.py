import hashlib, struct, subprocess, sys, time

W = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
FLDIR = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
PY = sys.executable

ref = hashlib.md5(open(W + '/mach-native-write', 'rb').read()).hexdigest()
for f in ('itn-peek-step3.bin', 'itn-peek-step4.bin'):
    d = open(W + '/' + f, 'rb').read()
    n = struct.unpack_from('<I', d, 24)[0]
    h = hashlib.md5(d[32:32 + n]).hexdigest()
    assert h == ref, (f, h, ref)
print('both payloads embed exact new kernel md5', ref, flush=True)


def run_fl(args, timeout=120):
    try:
        r = subprocess.run([PY, FL] + args, cwd=FLDIR, capture_output=True, text=True, timeout=timeout)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def fresh_loader_from_reboot(tag):
    rc, out = run_fl(['reboot', 'bootloader'], timeout=60)
    print(f'[{tag}] reboot-bootloader rc={rc} {out[-80:]}', flush=True)
    time.sleep(15)
    t0 = time.time()
    while time.time() - t0 < 120:
        rc, out = run_fl(['getvar', 'product'], timeout=35)
        if rc == 0 and 'xnuloader' in out:
            print(f'[{tag}] fresh xnuloader up ({time.time()-t0:.1f}s)', flush=True)
            return True
        time.sleep(3)
    return False


def extract_ufs_logs(tag):
    import os
    for idx in (1, 2, 3):
        lp = W + f'/{tag}_live{idx}.txt'
        if not os.path.exists(lp):
            continue
        raw = open(lp, 'rb').read()
        txt = raw.decode('latin1', 'replace')
        # filter printable lines
        kls = []
        for ln in txt.splitlines():
            pr = sum(1 for c in ln if 32 <= ord(c) < 127 or c == '\t')
            if len(ln) > 0 and pr / len(ln) < 0.85:
                continue
            lo = ln.lower()
            if ('ufs' in lo or 'native' in lo or 'panic' in lo) and 'firmware table' not in ln:
                kls.append(ln)
        print(f'=== {tag}_live{idx}: total_bytes={len(raw)} ufs_panic_lines={len(kls)} ===', flush=True)
        # skip cmdline repeated and firmware tables; show first 12 and last 35
        uniq_show = [l for l in kls if not l.startswith('cmdline:')]
        for ln in uniq_show[:40]:
            print('  K:', ln[:240], flush=True)
        if len(uniq_show) > 40:
            print('  ... tail ...', flush=True)
            for ln in uniq_show[-25:]:
                print('  K:', ln[:240], flush=True)


# Phase A: clean loader via reboot -> step 3
if not fresh_loader_from_reboot('pre-A'):
    sys.exit('no fresh loader for A')
p1 = subprocess.run([PY, W + '/run_live_test.py', W + '/itn-peek-step3.bin', 's3_lp2'], capture_output=True, text=True, timeout=900)
print('A script rc=', p1.returncode, flush=True)
for ln in (p1.stdout or '').splitlines():
    if 'flash rc' in ln or 'oem log' in ln:
        print(ln, flush=True)
extract_ufs_logs('s3_lp2')

# Phase B: clean loader via reboot -> step 4
if not fresh_loader_from_reboot('pre-B'):
    sys.exit('no fresh loader for B')
p2 = subprocess.run([PY, W + '/run_live_test.py', W + '/itn-peek-step4.bin', 's4_lp2'], capture_output=True, text=True, timeout=900)
print('B script rc=', p2.returncode, flush=True)
for ln in (p2.stdout or '').splitlines():
    if 'flash rc' in ln or 'oem log' in ln:
        print(ln, flush=True)
extract_ufs_logs('s4_lp2')
