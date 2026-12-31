import struct, hashlib, sys

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
SRC = W + r'\itn-wifi-persist.bin'
DST = W + r'\itn-wifi-bt-persist.bin'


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
assert 'bt=0' in old.split()
cmd = old.replace('bt=0', 'bt=1 bt_ldo=ldoa16 bt_ldo_mv=3024')
print('cmdline len', len(cmd))
assert len(cmd) + 55 <= 608
for t in ['wifi=1', 'wifi_bdf_native=1', 'wifi_rails=smpa6:950,smpa4:1800,smpa5:1900,smpc8:1350',
          'bt=1', 'bt_ldo=ldoa16', 'bt_ldo_mv=3024', 'ufs=2', 'ufs_write=1', 'var_store=1',
          'var_save_every=25', 'loader_return_after=120']:
    assert t in cmd.split(), t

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

# verify round-trip and identity of kernel/ramdisk
chk = parse(DST)
assert chk[0][2] == items[0][2] and chk[1][2] == items[1][2]
assert chk[2][2].rstrip(b'\0').decode('ascii') == cmd
print('wrote', DST, len(out), 'kernel sha', hashlib.sha256(chk[0][2]).hexdigest()[:16],
      'ramdisk sha', hashlib.sha256(chk[1][2]).hexdigest()[:16])
print(cmd)
