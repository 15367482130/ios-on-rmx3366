import sys, os, time
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

ROOT = '/root/work/sysroot_full'
MAN = '/root/work/system_full.manifest'
LIMIT = 2 << 20

have = set()
for ln in open(MAN, 'r', encoding='utf-8', errors='replace'):
    f = ln.rstrip('\n').split('\t')
    if len(f) >= 4:
        have.add(f[3])
print('manifest entries', len(have), flush=True)

t0 = time.time()
c = A.Container('/root/work/ios165/rootfs.dmg')
v = A.pick_volume(c, None)
added = []
skipped_big = []
for p, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    if not name.endswith('.metallib') or dt != 8:
        continue
    rel = p.lstrip('/')
    if rel in have:
        continue
    ino = v.inode(fid)
    data = ino.contents()
    if len(data) > LIMIT:
        skipped_big.append((rel, len(data)))
        continue
    dst = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(data)
    os.chmod(dst, 0o644)
    added.append((rel, len(data), oct(ino.mode), ino.owner, ino.group))

with open(MAN, 'a', encoding='utf-8') as mf:
    for rel, size, mode, uid, gid in added:
        mf.write('100644\t0\t0\t%s\n' % rel)
print('walk t=%.0fs  added %d files, %.1f MB' % (time.time() - t0, len(added), sum(a[1] for a in added) / 1048576.0))
for rel, size, mode, uid, gid in added:
    print('ADD %9d %s  orig mode=%s uid=%s gid=%s' % (size, rel, mode, uid, gid))
print('skipped >2MB:', len(skipped_big))
for rel, size in sorted(skipped_big, key=lambda x: -x[1]):
    print('BIG %10d %s' % (size, rel))