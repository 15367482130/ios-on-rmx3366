import struct, time, sys

W = '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/'
src = W + 'itn-metal-b147.bin'
rd = W + sys.argv[1]
out = W + sys.argv[2]
ret = sys.argv[3] if len(sys.argv) > 3 else '0'
kern = sys.argv[4] if len(sys.argv) > 4 else '/root/work/itn-kernel-b155.mach'
cafps = sys.argv[5] if len(sys.argv) > 5 else '60'
mic = sys.argv[6] if len(sys.argv) > 6 else '4'
extra = sys.argv[7:] if len(sys.argv) > 7 else []

d = open(src, 'rb').read()
magic, size = struct.unpack_from('<II', d, 0)
assert magic == 0x50554E58
off, items = 8, []
while off + 24 <= 8 + size:
    nm = d[off:off + 16].split(b'\0')[0].decode('latin1')
    n, res = struct.unpack_from('<II', d, off + 16)
    data = d[off + 24:off + 24 + n]
    items.append([nm, res, data])
    off += 24 + n + (-n % 16)

cmd = items[2][2].rstrip(b'\0').decode('ascii')
toks = []
for t in cmd.split():
    if t.startswith('epoch='):
        toks.append('epoch=%d' % int(time.time()))
    elif t.startswith('loader_return_after=') or t.startswith('mic=') or t.startswith('ca_fps=') or t == 'bt=0':
        continue
    elif any(t.split('=', 1)[0] == e.split('=', 1)[0] for e in extra):
        continue
    else:
        toks.append(t)
if mic != '0':
    toks.append('mic=' + mic)
toks.append('ca_fps=' + cafps)
toks.extend(extra)
if ret != '0':
    toks.append('loader_return_after=' + ret)
cmd = ' '.join(toks)
print('cmd len', len(cmd))
assert len(cmd) + 55 <= 608
print(cmd)

items[0][2] = open(kern, 'rb').read()
items[1][2] = open(rd, 'rb').read()
items[2][2] = cmd.encode('ascii') + b'\0'

o = bytearray(struct.pack('<II', 0x50554E58, 0))
for nm, res, data in items:
    o += nm.encode('latin1')[:16].ljust(16, b'\0')
    o += struct.pack('<II', len(data), res)
    o += data
    o += b'\0' * (-len(data) % 16)
struct.pack_into('<I', o, 4, len(o) - 8)
open(out, 'wb').write(o)
print('wrote', out, len(o))
