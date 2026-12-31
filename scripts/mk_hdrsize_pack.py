import struct, zlib, sys, os

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
src = BASE + r'/baseline/ios-on-rmx3366-exp-v1/loader-logfix.img'
loaderf = sys.argv[1] if len(sys.argv) > 1 else BASE + r'/work/loader-gpt-hook.efi'
dst = sys.argv[2] if len(sys.argv) > 2 else BASE + r'/work/loader-gpt-hook-hdrsize.img'

d = open(src, 'rb').read()
GZ = d.find(b'\x1f\x8b\x08', 0x800)
p = zlib.decompressobj(16 + zlib.MAX_WBITS)
blob = p.decompress(d[GZ:]); assert p.eof
dtb = p.unused_data
new_loader = open(loaderf, 'rb').read()

# replace loader.efi inside XNUP, growing XNUP (same logic as replace_loader_hook.py)
i = blob.find(b'XNUP', 0x300000 - 0x100); assert i > 0
sz = struct.unpack_from('<I', blob, i + 4)[0]
off, end = i + 8, i + 8 + sz
parts = []
while off + 24 <= end:
    nm = blob[off:off + 16].split(b'\0')[0].decode('latin1')
    if not nm: break
    n, res = struct.unpack_from('<II', blob, off + 16)
    pl = new_loader if nm == 'loader.efi' else blob[off + 24:off + 24 + n]
    h = bytearray(24); h[0:len(nm)] = nm.encode('latin1')
    struct.pack_into('<II', h, 16, len(pl), res)
    parts.append(bytes(h) + pl + b'\0' * (-len(pl) % 16))
    off += 24 + n + (-n % 16)
body = b''.join(parts)
xnup = b'XNUP' + struct.pack('<I', len(body)) + body
newblob = blob[:i] + xnup + blob[end:]

gz = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
gzdata = gz.compress(newblob) + gz.flush()
kernel = gzdata + dtb
hdr = bytearray(d[:2048])
struct.pack_into('<I', hdr, 8, len(kernel))
out = bytearray(hdr)
out += kernel
out += b'\0' * ((-len(out)) % 4096)
open(dst, 'wb').write(out)
print('wrote', dst, len(out), 'kernel', len(kernel), 'hdr kernel_size', struct.unpack_from('<I', hdr, 8)[0],
      'orig hdr kernel_size', struct.unpack_from('<I', d, 8)[0])
