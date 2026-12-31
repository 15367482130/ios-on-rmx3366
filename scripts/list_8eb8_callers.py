import struct
from dis_ufs import data, dis

res = []
for off in range(0x1000, 0x19000, 4):
    w = struct.unpack_from('<I', data, off)[0]
    if (w >> 26) == 0x25:
        imm26 = w & 0x3ffffff
        if imm26 & 0x2000000:
            imm26 -= 0x4000000
        if off + (imm26 << 2) == 0x8eb8:
            res.append(off)

print('BL callers of 0x8eb8:', [hex(x) for x in res])
for a in res:
    print(f'--- caller {a:#x} ---')
    print(dis(max(0x1000, a - 0x18), a + 8))
