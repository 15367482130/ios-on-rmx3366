import sys
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A
c = A.Container('/root/work/ios165/rootfs.dmg')
v = A.pick_volume(c, None)
n = 0
for p, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    if 'dyld_shared_cache' in name or 'com.apple.dyld' in p:
        ino = v.inode(fid)
        size = ino.size if hasattr(ino, 'size') else -1
        print(p, name, dt, size, flush=True)
        n += 1
        if n > 40:
            break
print('done', n)