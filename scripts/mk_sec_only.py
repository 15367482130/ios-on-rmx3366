import struct, os
BASE = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21'
src = os.path.join(BASE, 'work', 'loader-gpt-hook.efi')
dst = os.path.join(BASE, 'work', 'loader-sec-only.efi')
b = bytearray(open(src, 'rb').read())
bl_off = 0x400 + (0xa100a0c4 - 0xa1001000)
assert struct.unpack_from('<I', b, bl_off)[0] == 0x941d97cf
struct.pack_into('<I', b, bl_off, 0x97ffe3d1)  # original bl -> 0xa1003008
open(dst, 'wb').write(b)
print('wrote', dst, len(b), 'BL restored')
