import struct, sys, os
src = sys.argv[1]
outdir = sys.argv[2]
os.makedirs(outdir, exist_ok=True)
d = open(src, 'rb').read()
magic, size = struct.unpack_from('<II', d, 0)
assert magic == 0x50554E58, hex(magic)
off, end = 8, 8 + size
while off + 24 <= end:
    name = d[off:off+16].split(b'\0')[0].decode('latin1')
    n, _res = struct.unpack_from('<II', d, off + 16)
    if not name:
        break
    data = d[off+24:off+24+n]
    print(name, n)
    p = os.path.join(outdir, name)
    open(p, 'wb').write(data)
    if name == 'cmdline':
        print('  cmdline:', data.rstrip(b'\0').decode('latin1'))
    off += 24 + n + (-n % 16)