import sys, os
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

ROOT = '/root/work/sysroot_full'
MAN = '/root/work/system_full.manifest'
WANT = ['System/Library/Frameworks/VideoToolbox.framework/default.metallib']
have = set()
for ln in open(MAN, 'r', encoding='utf-8', errors='replace'):
    f = ln.rstrip('\n').split('\t')
    if len(f) >= 4:
        have.add(f[3])

c = A.Container('/root/work/ios165/rootfs.dmg')
v = A.pick_volume(c, None)
got = {}
for p, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    rel = p.lstrip('/')
    if rel in WANT and dt == 8:
        ino = v.inode(fid)
        data = ino.contents()
        dst = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
        os.chmod(dst, 0o644)
        got[rel] = len(data)
        if rel not in have:
            with open(MAN, 'a', encoding='utf-8') as mf:
                mf.write('100644\t0\t0\t%s\n' % rel)
            have.add(rel)
print('extracted', got)