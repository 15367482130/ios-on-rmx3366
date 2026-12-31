import hashlib, struct, sys, zlib

BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
base_path = BASE + r'/baseline/ios-on-rmx3366-exp-v1/loader-logfix.img'
loader_path = sys.argv[1] if len(sys.argv) > 1 else BASE + r'/work/loader-gpt-hook.efi'
out_path = sys.argv[2] if len(sys.argv) > 2 else BASE + r'/work/loader-gpt-hook.img'

d = open(base_path, 'rb').read()
new_loader = open(loader_path, 'rb').read()
assert d[:8] == b'ANDROID!'
GZ = d.find(b'\x1f\x8b\x08', 0x800)
assert 0x800 <= GZ < 0x1000, hex(GZ)

probe = zlib.decompressobj(16 + zlib.MAX_WBITS)
blob = probe.decompress(d[GZ:])
assert probe.eof
stream_len = len(d) - GZ - len(probe.unused_data)
tail = d[GZ + stream_len:]
print(f'gzip stream {stream_len} at {GZ:#x}, blob {len(blob):#x}, DTB {len(tail)}')

i = blob.find(b'XNUP', 0x300000 - 0x100)
assert i > 0
sz = struct.unpack_from('<I', blob, i + 4)[0]
off, end = i + 8, i + 8 + sz
entries = []
while off + 24 <= end:
    name = blob[off:off + 16].split(b'\0')[0].decode('latin1')
    if not name:
        break
    n, res = struct.unpack_from('<II', blob, off + 16)
    entries.append((name, blob[off + 24:off + 24 + n], res))
    off += 24 + n + (-n % 16)
assert entries and entries[0][0] == 'loader.efi'
print('entries:', [(nm, len(pl)) for nm, pl, _ in entries])

# rebuild XNUP container with the new loader (blob may grow)
parts = []
for nm, pl, res in entries:
    payload = new_loader if nm == 'loader.efi' else pl
    hdr = bytearray(24)
    hdr[0:len(nm)] = nm.encode('latin1')
    struct.pack_into('<II', hdr, 16, len(payload), res)
    parts.append(bytes(hdr) + payload + b'\0' * (-len(payload) % 16))
body = b''.join(parts)
xnup = b'XNUP' + struct.pack('<I', len(body)) + body
newblob = blob[:i] + xnup + blob[end:]
print('new blob', len(newblob), 'delta', len(newblob) - len(blob), 'XNUP size', len(body))

best = None
for level in (9, 8, 7, 6, 5, 4, 3, 2, 1):
    packer = zlib.compressobj(level, zlib.DEFLATED, 31)
    cand = packer.compress(newblob) + packer.flush()
    if best is None or len(cand) < len(best):
        best = cand
    if len(cand) <= stream_len:
        best = cand
        break
if len(best) > stream_len:
    from zopfli.gzip import compress as zopfli_gzip
    best = zopfli_gzip(newblob)
    print('zopfli gzip:', len(best), 'limit', stream_len)
assert best[:3] == b'\x1f\x8b\x08'
assert len(best) <= stream_len, f'recompressed {len(best)} > {stream_len}'
padded = best + b'\0' * (stream_len - len(best))
out = d[:GZ] + padded + tail
assert len(out) == len(d)
open(out_path, 'wb').write(out)

chk = zlib.decompressobj(16 + zlib.MAX_WBITS)
back = chk.decompress(out[GZ:])
assert chk.eof and len(back) == len(newblob)
j = back.find(b'XNUP', 0x300000 - 0x100)
assert back[j:j + len(xnup)] == xnup
assert back[j + 8 + 24:j + 8 + 24 + len(new_loader)] == new_loader
print(f'wrote {out_path}: {len(out)} bytes, gzip {len(best)} padded to {stream_len}')
print('base md5', hashlib.md5(d).hexdigest()[:12], '-> new', hashlib.md5(out).hexdigest()[:12])
