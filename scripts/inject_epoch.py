"""Rebuild a payload with a fresh `epoch=<current unix seconds>` in its cmdline.

Usage: python work/inject_epoch.py [out_path]
Base: work/itn-final-persist.bin (kernel + ramdisk byte-identical).
"""
import struct, sys, time

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
SRC = W + r'\itn-final-persist.bin'
DST = sys.argv[1] if len(sys.argv) > 1 else W + r'\itn-final-epoch.bin'


def parse(p):
    d = open(p, 'rb').read()
    magic, size = struct.unpack_from('<II', d, 0)
    assert magic == 0x50554E58 and size == len(d) - 8
    off, end = 8, 8 + size
    it = []
    while off + 24 <= end:
        nm = d[off:off + 16].split(b'\0')[0].decode('latin1')
        n, res = struct.unpack_from('<II', d, off + 16)
        it.append([nm, res, d[off + 24:off + 24 + n]])
        off += 24 + n + (-n % 16)
    return it


items = parse(SRC)
assert [x[0] for x in items] == ['kernel', 'ramdisk', 'cmdline']
old = items[2][2].rstrip(b'\0').decode('ascii')
toks = [t for t in old.split(' ') if t and not t.startswith('epoch=')]
now = int(time.time())
cmd = 'epoch=%d %s' % (now, ' '.join(toks))
print('epoch', now, 'cmdline len', len(cmd))
assert len(cmd) + 55 <= 608

items[2][2] = cmd.encode('ascii') + b'\0'
out = bytearray()
out += struct.pack('<II', 0x50554E58, 0)
for name, res, data in items:
    out += name.encode('latin1').ljust(16, b'\0')
    out += struct.pack('<II', len(data), res)
    out += data
    out += b'\0' * (-len(data) % 16)
struct.pack_into('<I', out, 4, len(out) - 8)
open(DST, 'wb').write(out)
chk = parse(DST)
assert chk[0][2] == items[0][2] and chk[1][2] == items[1][2]
assert chk[2][2].rstrip(b'\0').decode('ascii') == cmd
print('wrote', DST, len(out))
print(cmd)
