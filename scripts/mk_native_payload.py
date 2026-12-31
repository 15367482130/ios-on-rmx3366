#!/usr/bin/env python3
"""Build XNUP payload with our native-write XNU kernel and ufs_native_write=1 cmdline."""
import os, struct

BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
SRC = os.path.join(BASE, 'baseline', 'ios-on-rmx3366-exp-v1', 'itn-exp.bin')
OLD = os.path.join(BASE, 'work', 'itn-persist.bin')
KERN = os.environ.get('KERN_OVERRIDE', os.path.join(BASE, 'work', 'mach-native-write'))
import sys
PLAIN = '--plain' in sys.argv
NOHC = '--no-hcinit' in sys.argv
STEP = [a.split('=',1)[1] for a in sys.argv if a.startswith('--step=')]
DST = os.path.join(BASE, 'work', os.environ.get('OUT_NAME') or ('itn-newkern-plain.bin' if PLAIN else ('itn-native-nohc.bin' if NOHC else 'itn-native.bin')))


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
        nb = name.encode('latin1')
        out += nb.ljust(16, b'\0')
        out += struct.pack('<II', len(data), res)
        out += data
        out += b'\0' * (-len(data) % 16)
    struct.pack_into('<I', out, 4, len(out) - 8)
    open(path, 'wb').write(out)
    return len(out)


items = unpack(SRC)
old_items = unpack(OLD)
assert items[0][0] == 'kernel'
kernel = open(KERN, 'rb').read()
print('kernel size', len(kernel), 'old', len(items[0][2]))
items[0][2] = kernel

cmdline = [it for it in old_items if it[0] == 'cmdline'][0][2].rstrip(b'\0').decode('ascii')
drop_prefixes = ('modem=', 'cell=', 'modem_fw_base=', 'modem_chans=',
                 'modem_bringup=', 'modem_tftp=', 'modem_blk=', 'hk_data=', 'var_data=', 'var_data_format=')
toks = [t for t in cmdline.split(' ') if t.strip() and not t.startswith(drop_prefixes)]
extra = [] if PLAIN else (['ufs_native_write=1'] if NOHC else ['ufs_native=1', 'ufs_native_write=1'])
if STEP and not PLAIN:
    extra.append('ufs_native_step=' + STEP[0])
for t in extra:
    if t not in toks:
        toks.append(t)
s = ' '.join(toks)
print('cmdline len', len(s), 'limit', 588, 'tail:', ' '.join(toks[-8:]))
assert len(s) <= 588
assert len(s) + 17 + 1 <= 608
for it in items:
    if it[0] == 'cmdline':
        it[2] = s.encode('ascii') + b'\0'
print('payload size', pack(items, DST))
print('wrote', DST)
