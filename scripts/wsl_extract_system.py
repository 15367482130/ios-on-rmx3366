import sys, os, time
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

SRC = '/root/work/system_full.apfs'
DST = '/root/work/sysroot_full'
MAN = '/root/work/system_full.manifest'

t0 = time.time()
c = A.Container(SRC)
v = A.pick_volume(c, None)
os.makedirs(DST, exist_ok=True)
n = 0
man = open(MAN, 'wb')
for path, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    ino = v.inode(fid)
    p = DST + path
    rel = path.lstrip('/')
    if ino is None:
        print('NO INODE', path, dt)
        continue
    mode, uid, gid = ino.mode, ino.owner, ino.group
    if dt == 4:
        os.makedirs(p, exist_ok=True)
        try:
            os.chmod(p, mode & 0o7777)
            os.chown(p, uid, gid)
        except OSError as e:
            print('meta err', path, e)
        man.write(('%o\t%d\t%d\t%s\n' % (mode, uid, gid, rel)).encode('utf-8', 'surrogateescape'))
    elif dt == 10:
        tgt = ino.symlink_target_bytes()
        if os.path.lexists(p):
            os.unlink(p)
        os.symlink(tgt, p)
        try:
            os.lchown(p, uid, gid)
        except OSError as e:
            print('lchown err', path, e)
        man.write(('%o\t%d\t%d\t%s\t' % (mode, uid, gid, rel)).encode('utf-8', 'surrogateescape') + tgt + b'\n')
    else:
        data = ino.contents() if ino else b''
        with open(p, 'wb') as f:
            f.write(data)
        try:
            os.chmod(p, mode & 0o7777)
            os.chown(p, uid, gid)
        except OSError as e:
            print('meta err', path, e)
        man.write(('%o\t%d\t%d\t%s\n' % (mode, uid, gid, rel)).encode('utf-8', 'surrogateescape'))
    n += 1
    if n % 2000 == 0:
        print('%d entries, %.0fs, last %s' % (n, time.time() - t0, path), flush=True)
man.close()
print('DONE %d entries in %.0fs' % (n, time.time() - t0))