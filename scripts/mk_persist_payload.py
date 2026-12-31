import struct, sys

SRC = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1\itn-exp.bin'
DST = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\itn-persist.bin'

d = open(SRC, 'rb').read()
magic, size = struct.unpack_from('<II', d, 0)
assert magic == 0x50554E58
off, end = 8, 8 + size
items = []
while off + 24 <= end:
    name = d[off:off+16].split(b'\0')[0].decode('latin1')
    if not name:
        break
    n, res = struct.unpack_from('<II', d, off + 16)
    items.append([name, res, d[off+24:off+24+n]])
    off += 24 + n + (-n % 16)

assert items and items[0][0] == 'kernel'
i = [k for k, it in enumerate(items) if it[0] == 'cmdline'][0]
old = items[i][2].rstrip(b'\0').decode('ascii')
toks = [t for t in old.split(' ') if t.strip()]
print('old tokens', len(toks), 'len', len(old))

drop = {'hk_data_mb=1024', 'modem_quiet=3'}
new = []
for t in toks:
    if t in drop or t.startswith('epoch='):
        continue
    if t.startswith('ufs_write='):
        t = 'ufs_write=1'
    elif t.startswith('hk_data='):
        t = 'hk_data=1'
    elif t.startswith('var_store='):
        t = 'var_store=1'
    new.append(t)
new += ['darwin_lba=25374720', 'darwin_blocks=5242875']
s = ' '.join(new)
print('new len', len(s), 'tokens', len(new))
assert len(s) <= 588, len(s)
assert len(s) + 17 + 1 <= 608          # loader prefix "debug=0x8 " + "rd=md0 " + NUL
items[i][2] = s.encode('ascii') + b'\0'

out = bytearray()
out += struct.pack('<II', magic, 0)
for name, res, data in items:
    nb = name.encode('latin1')
    out += nb.ljust(16, b'\0')
    out += struct.pack('<II', len(data), res)
    out += data
    out += b'\0' * (-len(data) % 16)
struct.pack_into('<I', out, 4, len(out) - 8)
open(DST, 'wb').write(out)
print('wrote', DST, len(out))
print(s)