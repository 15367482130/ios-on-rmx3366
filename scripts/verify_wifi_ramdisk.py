import sys
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A


def snapshot(path):
    c = A.Container(path)
    v = A.pick_volume(c, None)
    out = {}
    for p, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
        ino = v.inode(fid)
        if dt == 4:
            out[p] = ('dir',)
        elif dt == 10:
            out[p] = ('link', ino.symlink_target_bytes() if ino else b'')
        else:
            out[p] = ('file', ino.contents() if ino else b'')
    return out


W = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work'
old = snapshot(W + '/rd_fixed.apfs')
new = snapshot(W + '/rd_wifi.apfs')
print('old entries', len(old), 'new entries', len(new))
added = sorted(set(new) - set(old))
removed = sorted(set(old) - set(new))
changed = sorted(k for k in set(old) & set(new) if old[k] != new[k])
print('added', added[:10], 'removed', removed[:10], 'changed', changed[:10])
assert added == ['/fw/mac'], added
assert not removed and not changed
mac = new['/fw/mac'][1]
print('/fw/mac content', repr(mac))
assert mac.count(b':') == 5 and mac.startswith(b'02:')
vs = new['/bin/var_store'][1]
assert b'kern.hackios.var_save' in vs and b'kern.hakios.' not in vs
for f in ['/fw/amss.bin', '/fw/m3.bin', '/fw/12wlan.b0c', '/fw/qca6390-bdwlan.elf']:
    assert f in new and len(new[f][1]) > 10000, f
print('APFS ramdisk verification OK')
