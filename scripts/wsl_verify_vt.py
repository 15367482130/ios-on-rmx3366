import sys
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A
c = A.Container('/root/work/system_metal.apfs'); v = A.pick_volume(c, None)
want = 'System/Library/Frameworks/VideoToolbox.framework/default.metallib'
found = None
for p, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    if p.lstrip('/') == want:
        ino = v.inode(fid)
        data = ino.contents()
        found = (dt, len(data), data[:4])
print('found:', found)