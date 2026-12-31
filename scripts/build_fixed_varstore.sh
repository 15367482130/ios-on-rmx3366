#!/bin/bash
set -e
export PATH=/root/work/instantnoodle-xnu/xnu-deps/host/bin:$PATH
U=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/userland
B=/root/work/vs_build
rm -rf "$B"
mkdir -p "$B"
XC=/root/work/instantnoodle-xnu/xnu-deps/host/bin/xnu-clang
CC="$XC -arch arm64 -Os -static -nostdlib -ffreestanding -fno-stack-protector -fno-builtin -Wall -Wextra"
LD="-Wl,-e,_start -Wl,-pagezero_size,0x100000000"

$CC -I"$U/libmini" -c "$U/libmini/mini.c" -o "$B/mini.o"
$CC -c "$U/libmini/start.S" -o "$B/start.o"
$CC -I"$U/libmini" $LD -o "$B/var_store" "$U/src/var_store.c" "$B/mini.o" "$B/start.o"

python3 - << 'EOF'
d = open('/root/work/vs_build/var_store', 'rb').read()
print('new var_store size', len(d), 'magic', d[:4].hex())
print('contains kern.hackios.var_save:', b'kern.hackios.var_save' in d)
print('contains kern.hackios.var_busy:', b'kern.hackios.var_busy' in d)
print('contains misspelled kern.hakios:', b'kern.hakios.' in d)
assert b'kern.hackios.var_save' in d and b'kern.hackios.var_busy' in d
assert b'kern.hakios.' not in d
EOF

# Extract original ramdisk APFS tree onto ext4 preserving modes
python3 - << 'EOF'
import sys, os, stat
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

c = A.Container('/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/payload_rd.img')
v = A.pick_volume(c, None)
root_out = '/root/work/rd_extract'
if os.path.exists(root_out):
    import shutil; shutil.rmtree(root_out)
os.makedirs(root_out)

count = 0
for rel, name, fid, dt in A.walk(v, 1029):
    # walk starts with oid 1029 root? use ROOT_DIR_INO_NUM if defined
    pass

root_ino = getattr(A, 'ROOT_DIR_INO_NUM', 2)
items = list(A.walk(v, root_ino, path=''))
for p, name, fid, dt in items:
    dest = root_out + p
    ino = v.inode(fid)
    if ino is None:
        raise RuntimeError(f'no inode for {p}')
    mode = ino.mode
    if dt == 4 or stat.S_ISDIR(mode):
        os.makedirs(dest, exist_ok=True)
        os.chmod(dest, mode & 0o777)
    elif dt == 10 or stat.S_ISLNK(mode):
        target = ino.symlink_target_bytes().decode('utf-8')
        os.symlink(target, dest)
    else:
        data = ino.contents()
        with open(dest, 'wb') as f:
            f.write(data)
        os.chmod(dest, mode & 0o777)
    count += 1
print('extracted entries:', count)
# match build.sh permission hygiene (launchd refuses group/other writable plists)
for root, dirs, files in os.walk(root_out):
    for nm in dirs + files:
        p = os.path.join(root, nm)
        if not os.path.islink(p):
            os.chmod(p, os.stat(p).st_mode & ~0o022)
EOF

# Replace var_store binary
cp "$B/var_store" /root/work/rd_extract/bin/var_store
chmod 0755 /root/work/rd_extract/bin/var_store

# Rebuild APFS ramdisk with exact upstream mkapfs command
cd /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs
python3 mkapfs.py -z --plain fw -o /root/work/rd_fixed.apfs hackios=/root/work/rd_extract
python3 mkapfs.py -z --plain fw -o /root/work/rd_fixed.apfs hackios=/root/work/rd_extract | tail -2 || true
ls -la /root/work/rd_fixed.apfs
