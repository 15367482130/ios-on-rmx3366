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
    print(f'{f} embedded md5 {h} match={h==ref}', flush=True)
    assert h == ref


def run(args, timeout=600):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=FLDIR)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


# Step 1: step 3 below-4GB on current loader (script skips reflash if loader responsive)
rc, out = subprocess.run([PY, W + '/run_live_test.py', W + '/itn-peek-step3.bin', 's3_b4g'], capture_output=True, text=True, timeout=900)
print('=== STEP 3 OUTPUT ===', flush=True)
print(rc, flush=True)
# print UFS diag lines from summary
for ln in (out or '').splitlines():
    if any(k in ln for k in ('flash rc', 'oem log', 'list set to', 'diag step 3', 'usable: a list', 'pre-ring', 'IE ', 'switch_in', 'GPT', 'utshc', 'char' , 'lines=', 'HCS')):
        print(ln[:250], flush=True)
if 'switch_in' not in (out or '') and 'diag step 3: started' not in (out or ''):
    print('step 3 full log tail snippet:', (out or '')[-2500:], flush=True)

# Step 2: software reboot to fresh loader
rc, out = run([PY, FL, 'reboot', 'bootloader'], timeout=60)
print(f'reboot-bootloader rc={rc} {out[-120:]}', flush=True)
time.sleep(20)
t0 = time.time()
up = False
while time.time() - t0 < 120:
    rc, out = run([PY, FL, 'getvar', 'product'], timeout=35)
    if rc == 0 and 'xnuloader' in out:
        up = True
        print(f'fresh xnuloader responsive after {time.time()-t0:.1f}s', flush=True)
        break
    time.sleep(3)
if not up:
    sys.exit('fresh xnuloader not back after reboot-bootloader; stop before step 4')

# Step 3: step 4 doorbell below-4GB
p = subprocess.run([PY, W + '/run_live_test.py', W + '/itn-peek-step4.bin', 's4_b4g'], capture_output=True, text=True, timeout=900)
print('=== STEP 4 OUTPUT ===', flush=True)
print(p.returncode, flush=True)
for ln in (p.stdout or '').splitlines():
    if any(k in ln for k in ('flash rc', 'oem log', 'list set to', 'diag step', 'pre-ring', 'about to ring', 'rung', 'post-ring', 'R0', 'IE ', 'GPT', 'utrd', 'pan', 'char')):
        print(ln[:250], flush=True)
print('--- tail of step4 output ---', flush=True)
print((p.stdout or '')[-2000:], flush=True)
