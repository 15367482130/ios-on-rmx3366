import struct, zlib, os
BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
src = BASE + r'/baseline/ios-on-rmx3366-exp-v1/loader-logfix.img'
dst = BASE + r'/work/loader-zlib9-orig.img'
d = open(src, 'rb').read()
GZ = d.find(b'\x1f\x8b\x08', 0x800)
p = zlib.decompressobj(16 + zlib.MAX_WBITS)
blob = p.decompress(d[GZ:]); assert p.eof
stream_len = len(d) - GZ - len(p.unused_data)
tail = d[GZ + stream_len:]
c = zlib.compressobj(9, zlib.DEFLATED, 31)
s = c.compress(blob) + c.flush()
assert len(s) <= stream_len
padded = s + b'\0' * (stream_len - len(s))
out = d[:GZ] + padded + tail
assert len(out) == len(d)
open(dst, 'wb').write(out)
print('zlib9', len(s), 'pad', stream_len - len(s), 'wrote', dst)
