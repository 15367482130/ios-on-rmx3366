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
            out[p] = ('dir', oct(ino.mode))
        elif dt == 10:
            out[p] = ('link', ino.symlink_target_bytes(), oct(ino.mode))
        else:
            out[p] = ('file', ino.contents() if ino else b'', oct(ino.mode))
    return out


W = '/root/work'
old = snapshot(W + '/rd_wifi.apfs')
new = snapshot(W + '/rd_metal_vk.apfs')
print('old entries', len(old), 'new entries', len(new))
added = sorted(set(new) - set(old))
removed = sorted(set(old) - set(new))
changed = sorted(k for k in set(old) & set(new) if old[k] != new[k])
print('added  ', added)
print('removed', removed)
print('changed', changed)
expect = ['/lib/HKMetal.bundle', '/lib/HKMetal.bundle/HKMetal', '/lib/HKMetal.bundle/Info.plist',
          '/lib/libhackiosair.dylib', '/lib/libvulkan_freedreno.dylib', '/var/tmp']
assert added == expect, added
assert new['/var/tmp'][0] == 'link' and new['/var/tmp'][1] == b'/private/var/tmp', new['/var/tmp']
assert not removed and not changed, (removed, changed)
for k in added:
    v = new[k]
    print(k, v[0], v[-1], (len(v[1]) if v[0] == 'file' else (v[1] if v[0] == 'link' else '')))
assert new['/lib/HKMetal.bundle/HKMetal'][1] == open('/root/work/mtl_build/obj/HKMetal', 'rb').read()
assert new['/lib/HKMetal.bundle/Info.plist'][1] == open('/root/work/mtl_build/src/metal_plugin.plist', 'rb').read()
assert new['/lib/libhackiosair.dylib'][1] == open(W + '/stage/libhackiosair.dylib', 'rb').read()
assert new['/lib/libvulkan_freedreno.dylib'][1] == open(W + '/stage/libvulkan_freedreno.dylib', 'rb').read()
print('APFS metal+vk ramdisk verification OK')