import glob, hashlib, struct, subprocess, sys, time

W = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
FLDIR = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline/ios-on-rmx3366-exp-v1'
FL = FLDIR + r'/fb_libusb.py'
PY = sys.executable

ref = hashlib.md5(open(W + '/mach-native-write', 'rb').read()).hexdigest()
for f in ('itn-peek-step3.bin', 'itn-peek-step4.bin'):
    d = open(W + '/' + f, 'rb').read()
    n = struct.unpack_from('<I', d, 24)[0]
    h = hashlib.md5(d[32:32 + n]).hexdigest()
    print(f'{f} md5={h} match={h==ref}', flush=True)
    assert h == ref


def run_fl(args, timeout=120):
    try:
        r = subprocess.run([PY, FL] + args, cwd=FLDIR, capture_output=True, text=True, timeout=timeout)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def report_saved_logs(tag):
    for lp in sorted(glob.glob(W + f'/{tag}_live*.txt')):
        t = open(lp, 'rb').read().decode('utf-8', 'replace')
        kls = [ln for ln in t.splitlines() if ('ufs' in ln.lower() or 'native' in ln.lower()) and 'firmware table' not in ln]
        interesting = [ln for ln in kls if any(k in ln for k in ('list set to', 'diag step', 'pre-ring', 'about to ring', 'rung', 'post-ring', 'GPT', 'switch_in', 'READY for', 'FIRST WRITE', 'writes into', 'usable: a list', 'area', 'FAILED', 'OK'))]
        print(f'--- {lp} size={len(t)} matched={len(interesting)} ---', flush=True)
        for ln in interesting[:60]:
            print('  K:', ln[:240], flush=True)


# Phase 1: step 3 with area at 0xa3f20000
p1 = subprocess.run([PY, W + '/run_live_test.py', W + '/itn-peek-step3.bin', 's3_lowpa'], capture_output=True, text=True, timeout=900)
print('step3 script rc=', p1.returncode, flush=True)
if p1.stdout:
    for ln in p1.stdout.splitlines():
        if 'flash rc' in ln or 'oem log' in ln:
            print(ln, flush=True)
report_saved_logs('s3_lowpa')

# Phase 2: reboot to fresh loader via stock reboot-bootloader
rc, out = run_fl(['reboot', 'bootloader'], timeout=60)
print(f'reboot-bootloader rc={rc} {out[-100:]}', flush=True)
time.sleep(20)
t0 = time.time()
up = False
while time.time() - t0 < 120:
    rc, out = run_fl(['getvar', 'product'], timeout=35)
    if rc == 0 and 'xnuloader' in out:
        up = True
        print(f'fresh loader responsive after {time.time()-t0:.1f}s', flush=True)
        break
    time.sleep(3)
if not up:
    sys.exit('loader did not come back after reboot; stop before step 4')

# Phase 3: step 4 doorbell with area at 0xa3f20000
p2 = subprocess.run([PY, W + '/run_live_test.py', W + '/itn-peek-step4.bin', 's4_lowpa'], capture_output=True, text=True, timeout=900)
print('step4 script rc=', p2.returncode, flush=True)
if p2.stdout:
    for ln in p2.stdout.splitlines():
        if 'flash rc' in ln or 'oem log' in ln:
            print(ln, flush=True)
report_saved_logs('s4_lowpa')
