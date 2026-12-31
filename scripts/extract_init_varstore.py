import subprocess, os

WSL_W = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
APFS = f'{WSL_W}/upstream/tools/apfs/apfs.py'
IMG = f'{WSL_W}/system_full.apfs'

for ls_p in ['redwood', 'redwood/bin', 'sbin']:
    r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'python3', APFS, 'ls', IMG, ls_p], capture_output=True, text=True)
    if ls_p.startswith('redwood'):
        print(f'=== ls {ls_p} ===')
        print((r.stdout or '')[:2000], r.stderr[:200])

for path in ['sbin/launchd', 'redwood/bin/var_store']:
    r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'python3', APFS, 'cat', IMG, path], capture_output=True)
    d = r.stdout
    print('=== cat', path, len(d), 'magic', d[:4].hex(), r.stderr.decode()[:100])
    for s in [b'var_data', b'hk_data', b'newfs_hfs', b'kept from earlier', b'kern.hackios.var_save', b'kern.hackios.var_busy', b'the data volume (var_data=hfs)', b'this kernel does not keep']:
        print('  ', s, d.count(s))
