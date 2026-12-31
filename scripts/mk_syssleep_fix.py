import struct, hashlib

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
P = W + r'\itn-final-persist.bin'


def parse(d):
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


items = parse(open(P, 'rb').read())
assert [x[0] for x in items] == ['kernel', 'ramdisk', 'cmdline']
old = items[2][2].rstrip(b'\0').decode('ascii')
toks = [t for t in old.split(' ') if t and t != 'syssleep=0']
cmd = ' '.join(toks + ['syssleep=0'])
assert 'syssleep=0' in cmd.split() and 'loader_return_after' not in cmd
assert len(cmd) + 55 <= 608
print('cmdline len', len(cmd), 'kernel sha', hashlib.sha256(items[0][2]).hexdigest()[:16],
      'ramdisk sha', hashlib.sha256(items[1][2]).hexdigest()[:16])
items[2][2] = cmd.encode('ascii') + b'\0'
out = bytearray()
out += struct.pack('<II', 0x50554E58, 0)
for name, res, data in items:
    out += name.encode('latin1').ljust(16, b'\0')
    out += struct.pack('<II', len(data), res)
    out += data
    out += b'\0' * (-len(data) % 16)
struct.pack_into('<I', out, 4, len(out) - 8)
open(P, 'wb').write(out)
chk = parse(open(P, 'rb').read())
assert chk[0][2] == items[0][2] and chk[1][2] == items[1][2]
assert chk[2][2].rstrip(b'\0').decode('ascii') == cmd
print('updated', P, len(out))
print(cmd)
