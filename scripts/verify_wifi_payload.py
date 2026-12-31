import struct, hashlib

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'


def parse(p):
    d = open(p, 'rb').read()
    magic, size = struct.unpack_from('<II', d, 0)
    assert magic == 0x50554E58 and size == len(d) - 8, (p, hex(magic), size, len(d) - 8)
    off, end = 8, 8 + size
    it = []
    while off + 24 <= end:
        nm = d[off:off + 16].split(b'\0')[0].decode('latin1')
        n, res = struct.unpack_from('<II', d, off + 16)
        it.append((nm, res, d[off + 24:off + 24 + n]))
        off += 24 + n + (-n % 16)
    return it


a = parse(W + r'\..\baseline\ios-on-rmx3366-exp-v1\itn-exp.bin')
b = parse(W + r'\itn-varfixed2.bin')
c = parse(W + r'\itn-wifi-persist.bin')
for nm, it in [('official', a), ('varfixed2', b), ('wifi-persist', c)]:
    print(nm, [(x[0], len(x[2])) for x in it], 'kernel sha', hashlib.sha256(it[0][2]).hexdigest()[:16])
assert a[0][2] == b[0][2] == c[0][2], 'kernel modified!'
assert c[1][2] == open(W + r'\rd_wifi.apfs', 'rb').read()
cmd = c[2][2].rstrip(b'\0').decode('ascii')
print('cmdline len', len(cmd))
print(cmd)
assert len(cmd) + 55 <= 608
for t in ['wifi=1', 'wifi_bdf_native=1', 'wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350',
          'bt=0', 'ufs=2', 'ufs_write=1', 'var_store=1', 'var_save_every=25', 'loader_return_after=120']:
    assert t in cmd.split(), t
print('payload verification OK')
