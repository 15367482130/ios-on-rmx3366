import subprocess, os

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
WSL_W = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
APFS = f'{WSL_W}/upstream/tools/apfs/apfs.py'
IMG = f'{WSL_W}/payload_rd.img'

r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'python3', APFS, 'tree', IMG, '/'], capture_output=True, text=True)
lines = (r.stdout or '').splitlines()
print('tree lines:', len(lines))
for ln in lines:
    if any(k in ln for k in ('init', 'var_store', 'newfs_hfs', 'launchd', 'bin')):
        print(' ', ln[:140])

for path in ['sbin/init', 'bin/var_store', 'sbin/init.d', 'init']:
    r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'python3', APFS, 'cat', IMG, path], capture_output=True)
    d = r.stdout
    if len(d) > 100:
        out = os.path.join(W, 'rd_' + path.replace('/', '_'))
        open(out, 'wb').write(d)
        print('=== cat', path, len(d), 'magic', d[:4].hex(), '===')
        for s in [b'var_data', b'hk_data', b'newfs_hfs', b'kept from earlier', b'kern.hackios.var_save', b'kern.hackios.var_busy', b'var_store', b'-- the data volume']:
            print('  ', s, d.count(s))
