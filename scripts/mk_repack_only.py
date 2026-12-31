import struct, zlib, os
from zopfli.gzip import compress as zopfli_gzip

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
src = BASE + r'/baseline/ios-on-rmx3366-exp-v1/loader-logfix.img'
dst = BASE + r'/work/loader-repack-only.img'
d = open(src, 'rb').read()
GZ = d.find(b'\x1f\x8b\x08', 0x800)
p = zlib.decompressobj(16 + zlib.MAX_WBITS)
blob = p.decompress(d[GZ:])
assert p.eof
stream_len = len(d) - GZ - len(p.unused_data)
tail = d[GZ + stream_len:]
c = zopfli_gzip(blob)
print('zopfli gzip', len(c), 'orig stream', stream_len)
assert len(c) <= stream_len
padded = c + b'\0' * (stream_len - len(c))
out = d[:GZ] + padded + tail
assert len(out) == len(d)
open(dst, 'wb').write(out)
print('wrote', dst, len(out))
