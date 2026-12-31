import os, struct, subprocess, sys, time

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = BASE + r'\work'
FLDIR = BASE + r'\baseline\ios-on-rmx3366-exp-v1'
FL = FLDIR + r'\fb_libusb.py'
SRC = FLDIR + r'\itn-exp.bin'
PAY = W + r'\itn-ufs2-official.bin'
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
    if t.startswith(('var_data=', 'var_data_format=', 'hk_data=', 'hk_data_mb=')):
        continue
    if t.startswith('ufs_write='):
        t = 'ufs_write=1'
    if t.startswith('var_store='):
        t = 'var_store=1'
    toks.append(t)
toks += ['darwin_lba=25374720', 'darwin_blocks=5242875']
new_cmd = ' '.join(toks)
cb = new_cmd.encode('ascii') + b'\0'
print('new cmdline len:', len(cb), 'slot:', cmd_n)
assert len(cb) <= cmd_n, f'cmdline too long: {len(cb)} > {cmd_n}'
d[cmd_off + 24:cmd_off + 24 + cmd_n] = cb + b'\0' * (cmd_n - len(cb))
open(PAY, 'wb').write(d)
assert len(d) == len(open(SRC, 'rb').read())
print('wrote payload (official kernel bytes 100% unchanged, exact same size):', len(d))
print('cmdline:', new_cmd, flush=True)


def run(args, timeout=120, cwd=FLDIR):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 1, str(e)


rc, out = run([PY, FL, 'getvar', 'product'], timeout=20)
print('pre-run getvar product:', rc, out, flush=True)
# Use `run` op (oem stop -> download payload -> oem run) reusing resident system.apfs ramdisk
rc, out = run([PY, FL, 'run', PAY], timeout=90)
print('fb_libusb run rc=', rc, 'out tail=', out[-250:], flush=True)
if rc != 0:
    sys.exit(3)

for idx, wait_s in enumerate((10, 15, 20), 1):
    time.sleep(wait_s)
    lp = W + f'/v17_official_live{idx}.txt'
    rc, out = run([PY, FL, 'log', lp], timeout=75)
    print(f'live log {idx} rc={rc} {out[-150:]!r}', flush=True)
    rc2, out2 = run([PY, FL, 'getvar', 'result'], timeout=20)
    print(f'  getvar result rc={rc2} {out2.strip()[-80:]!r}', flush=True)
    if os.path.exists(lp):
        txt = open(lp, 'rb').read().decode('utf-8', 'replace')
        print(f'  chars={len(txt)}', flush=True)
        for ln in txt.splitlines():
            lo = ln.lower()
            if ('ufs' in lo or 'darwin' in lo or 'var_store' in lo or 'rufs' in lo or 'takes writes' in lo or 'panic' in lo) and 'firmware table' not in lo:
                print('  K:', ln[:220], flush=True)
