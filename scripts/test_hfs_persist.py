import os, struct, subprocess, sys, time

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = BASE + r'\work'
FLDIR = BASE + r'\baseline\ios-on-rmx3366-exp-v1'
FL = FLDIR + r'\fb_libusb.py'
IMG = W + r'\loader-ufs15.img'
SRC = FLDIR + r'\itn-exp.bin'
PAY = W + r'\itn-hfs1-official.bin'
PY = sys.executable

d = bytearray(open(SRC, 'rb').read())
off = 8
cmd_off = cmd_n = None
while off + 24 <= len(d):
    nm = d[off:off + 16].split(b'\0')[0].decode('latin1')
    n = struct.unpack_from('<I', d, off + 16)[0]
    if nm == 'cmdline':
        cmd_off, cmd_n = off, n
        break
    off += 24 + n + (-n % 16)

orig_cmd = d[cmd_off + 24:cmd_off + 24 + cmd_n].rstrip(b'\0').decode('ascii')
toks = []
for t in orig_cmd.split(' '):
    if not t.strip():
        continue
    if t.startswith(('hk_data_mb=', 'var_store=', 'epoch=')):
        continue
    if t.startswith('ufs_write='):
        t = 'ufs_write=1'
    elif t.startswith('hk_data='):
        t = 'hk_data=1'
    toks.append(t)
toks += ['var_store=0', 'loader_return_after=60']
new_cmd = ' '.join(toks)
cb = new_cmd.encode('ascii') + b'\0'
print('cmdline len:', len(cb), 'slot:', cmd_n, flush=True)
assert len(cb) <= cmd_n, f'cmdline {len(cb)} exceeds slot {cmd_n}'
d[cmd_off + 24:cmd_off + 24 + cmd_n] = cb + b'\0' * (cmd_n - len(cb))
open(PAY, 'wb').write(d)
assert len(d) == os.path.getsize(SRC)
print('payload built (official kernel untouched):', PAY, flush=True)
print('cmdline:', new_cmd, flush=True)


def run(args, timeout=120, cwd=FLDIR):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


def get_result():
    rc, out = run([PY, FL, 'getvar', 'result'], timeout=15)
    return out


def print_data_lines(tag, path):
    if not os.path.exists(path):
        print(f'[{tag}] no log file at {path}', flush=True)
        return
    txt = open(path, 'rb').read().decode('utf-8', 'replace')
    hits = []
    for ln in txt.splitlines():
        lo = ln.lower()
        if any(k in lo for k in ('data volume', '/dev/hk_data', 'rhk_data', 'newfs_hfs', 'var_data',
                                 'takes writes', 'no write', 'rufs_darwin takes', 'kept from earlier',
                                 'mount the data volume', 'kern came back', 'kernel returned', 'sync')):
            if 'firmware table' in lo or 'CoreData' in ln or 'XPC' in ln:
                continue
            hits.append(ln.strip()[:220])
    # dedupe adjacent identical
    out_hits = []
    for h in hits:
        if not out_hits or out_hits[-1][:60] != h[:60]:
            out_hits.append(h)
    print(f'[{tag}] matched {len(out_hits)} data-volume lines (log size {len(txt)}):', flush=True)
    for h in out_hits[:45]:
        print('   ', h, flush=True)
    if len(out_hits) > 45:
        print('    ... last 15 ...', flush=True)
        for h in out_hits[-15:]:
            print('   ', h, flush=True)


# ---------------- Boot 1 ----------------
print('=== BOOT 1 (expect newfs_hfs format + fresh mount) ===', flush=True)
rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700)
print('boot1 flash rc=', rc, out[-160:], flush=True)
if rc != 0:
    sys.exit('boot1 flash failed')

time.sleep(25)
run([PY, FL, 'log', W + r'\hfs_boot1_live.txt'], timeout=75)
print_data_lines('boot1-live', W + r'\hfs_boot1_live.txt')

# wait for orderly return (loader_return_after=60)
t0 = time.time()
returned = False
while time.time() - t0 < 90:
    res = get_result()
    print(f'boot1 t+{time.time()-t0:.0f}s result: {res.strip()[-60:]!r}', flush=True)
    if 'running' not in res:
        returned = True
        break
    time.sleep(5)

# read full post-run log (or live if still running)
lp1 = W + r'\hfs_boot1_final.txt'
rc, out = run([PY, FL, 'log', lp1], timeout=90)
print(f'boot1 final log rc={rc} returned={returned}', flush=True)
print_data_lines('boot1-final', lp1)

if not returned:
    # try oem stop to bring it back cleanly
    print('boot1 did not self-return; sending oem stop', flush=True)
    sys.path.insert(0, FLDIR)
    import fb_libusb
    try:
        fb = fb_libusb.open_fastboot(0x4EE0, tries=3, delay=1)
        print('oem stop ->', fb.cmd('oem stop'), flush=True)
        for _ in range(10):
            time.sleep(3)
            rr = fb.cmd('getvar:result')
            print('after stop result:', rr, flush=True)
            if not str(rr).startswith('OKAYrunning'):
                break
    except Exception as e:
        print('oem stop exception:', e, flush=True)
        sys.exit(4)
    run([PY, FL, 'log', lp1], timeout=90)
    print_data_lines('boot1-poststop', lp1)

# ---------------- Boot 2 ----------------
print('=== BOOT 2 (expect kept from earlier boots) ===', flush=True)
rc, out = run([PY, FL, 'run', PAY], timeout=120)
print('boot2 run rc=', rc, out[-200:], flush=True)
if rc != 0:
    print('boot2 run failed; retrying via full flash', flush=True)
    rc, out = run([PY, FL, 'flash', IMG, '../system.apfs', PAY], timeout=700)
    print('boot2 fallback flash rc=', rc, flush=True)

time.sleep(30)
lp2 = W + r'\hfs_boot2_live.txt'
run([PY, FL, 'log', lp2], timeout=90)
print_data_lines('boot2-live', lp2)
