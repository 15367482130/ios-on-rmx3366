import subprocess, os

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
WSL_W = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
APFS = f'{WSL_W}/upstream/tools/apfs/apfs.py'
IMG = f'{WSL_W}/system_full.apfs'

for path, outname in [('/sbin/init', 'init_from_img'), ('/redwood/bin/var_store', 'var_store_from_img'), ('/bin/newfs_hfs', 'newfs_hfs_from_img')]:
    r = subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'python3', APFS, 'cat', IMG, path], capture_output=True)
    p = os.path.join(W, outname)
    open(p, 'wb').write(r.stdout)
    d = r.stdout
    print('===', path, len(d), 'magic', d[:4].hex(), 'stderr', r.stderr.decode()[:120])
    for s in [b'var_data', b'hk_data', b'newfs_hfs', b'kept from earlier', b'kern.hackios.var_save', b'kern.hackios.var_busy', b'var_save', b'var_store=1']:
        print('  ', s, d.count(s))
