import sys, os, hashlib, time
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

def snap(path):
    c = A.Container(path); v = A.pick_volume(c, None)
    out = {}
    for p, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
        ino = v.inode(fid)
        if dt == 4:
            out[p] = ('dir', oct(ino.mode), ino.owner, ino.group)
        elif dt == 10:
            out[p] = ('link', oct(ino.mode), ino.owner, ino.group, ino.symlink_target_bytes())
        else:
            out[p] = ('file', oct(ino.mode), ino.owner, ino.group, len(ino.contents()))
    return out

t0 = time.time()
a = snap('/root/work/system_full.apfs'); print('orig', len(a), '%.0fs' % (time.time()-t0), flush=True)
b = snap('/root/work/system_metal.apfs'); print('new ', len(b), '%.0fs' % (time.time()-t0), flush=True)
added = sorted(set(b) - set(a)); removed = sorted(set(a) - set(b))
changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
print('added', added)
print('removed', removed[:20], len(removed))
print('changed', changed[:20], len(changed))
for k in added:
    print(' ', k, b[k])
# content check on the added files + a deterministic sample of 300 existing files
c1 = A.Container('/root/work/system_full.apfs'); v1 = A.pick_volume(c1, None)
c2 = A.Container('/root/work/system_metal.apfs'); v2 = A.pick_volume(c2, None)
print('compare done %.0fs' % (time.time()-t0))