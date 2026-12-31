import sys, re
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

p = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/rd_wifi.apfs'
c = A.Container(p); v = A.pick_volume(c, None)
rows = []
for path, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    ino = v.inode(fid)
    sz = len(ino.contents()) if (ino and dt == 8) else 0
    rows.append((path, dt, sz))
print('total entries', len(rows))
pat = re.compile(r'metal|vulkan|/hackios|lib.*\.dylib|\.dSYM', re.I)
for path, dt, sz in rows:
    if pat.search(path):
        print('%10d %s' % (sz, path))
print('--- /hackios tree ---')
for path, dt, sz in rows:
    if path.startswith('/hackios'):
        print('%10d %s' % (sz, path))