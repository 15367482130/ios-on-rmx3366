import os, struct, subprocess, hashlib

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
W = BASE + r'\work'
wsl_src = '/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837'
subprocess.run(['wsl', '-d', 'Ubuntu-24.04', '--', 'cp', wsl_src, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/mach-ufs16-diag'], check=True)
kernel = open(W + r'\mach-ufs16-diag', 'rb').read()
assert b'HKD found_pa' in kernel and b'hakios-touch' in kernel

def unpack(path):
    d = open(path, 'rb').read()
    magic, size = struct.unpack_from('<II', d, 0)
    assert magic == 0x50554E58
    off, end = 8, 8 + size
    items = []
    while off + 24 <= end:
        name = d[off:off + 16].split(b'\0')[0].decode('latin1')
        if not name:
            break
        n, res = struct.unpack_from('<II', d, off + 16)
        items.append([name, res, d[off + 24:off + 24 + n]])
        off += 24 + n + (-n % 16)
    return items

def pack(items, path):
    out = bytearray(struct.pack('<II', 0x50554E58, 0))
    for name, res, data in items:
        nb2 = name.encode('latin1')
        out += nb2.ljust(16, b'\0') + struct.pack('<II', len(data), res) + data
        out += b'\0' * (-len(data) % 16)
    struct.pack_into('<I', out, 4, len(out) - 8)
    open(path, 'wb').write(out)
    return len(out)

SRC = BASE + r'\baseline\ios-on-rmx3366-exp-v1\itn-exp.bin'
orig_items = unpack(SRC)
official_cmd = [it[2] for it in orig_items if it[0] == 'cmdline'][0].rstrip(b'\0').decode('ascii')
toks = []
for t in official_cmd.split(' '):
    if not t.strip():
        continue
    if t.startswith(('var_data=', 'var_data_format=', 'hk_data=', 'hk_data_mb=')):
        continue
    if t.startswith('ufs='):
        t = 'ufs=0'
    if t.startswith('ufs_write='):
        t = 'ufs_write=0'
    if t.startswith('var_store='):
        t = 'var_store=0'
    toks.append(t)
new_cmd = ' '.join(toks)
orig_items[0][2] = kernel
for it in orig_items:
    if it[0] == 'cmdline':
        it[2] = new_cmd.encode('ascii') + b'\0'
pack(orig_items, W + r'\itn-ufs16-noufs.bin')
print('wrote itn-ufs16-noufs.bin, kernel md5', hashlib.md5(kernel).hexdigest())
print('cmdline:', new_cmd)
