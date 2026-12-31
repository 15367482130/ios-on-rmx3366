import sys
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

p = sys.argv[1]
c = A.Container(p); v = A.pick_volume(c, None)
for path, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    ino = v.inode(fid)
    sz = len(ino.contents()) if (ino and dt == 8) else 0
    print('%d\t%d\t%s' % (dt, sz, path))