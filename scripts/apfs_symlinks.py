import sys
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

p = sys.argv[1]
want = set(sys.argv[2:])
c = A.Container(p); v = A.pick_volume(c, None)
for path, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    if dt == 10 and (not want or path in want or any(path.startswith(w) for w in want)):
        ino = v.inode(fid)
        try:
            data = ino.contents()
        except Exception as e:
            data = b'<err %s>' % str(e).encode()
        sys.stdout.write('%s -> %r\n' % (path, data[:300]))