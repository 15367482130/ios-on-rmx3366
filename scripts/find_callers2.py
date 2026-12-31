import struct
from dis_ufs import data, dis

for off in range(0x1000, 0x19000, 4):
    w = struct.unpack_from('<I', data, off)[0]
    if (w >> 26) in (0x25, 0x05):  # BL or B
        imm26 = w & 0x3ffffff
        if imm26 & 0x2000000:
            imm26 -= 0x4000000
        t = off + (imm26 << 2)
        if 0x2690 <= t <= 0x26c0:
            print(f'{"BL" if (w>>26)==0x25 else "B"} at {off:#x} -> {t:#x}')
            print(dis(max(0x1000, off - 0x30), off + 0x40))

# search qword/word with value 0x26bc anywhere in whole file (check data sections)
for off in range(0, len(data), 4):
    w = struct.unpack_from('<I', data, off)[0]
    if w in (0x26bc, 0x26b8):
        print(f'32-bit ref at file off {off:#x}: {w:#x}')
