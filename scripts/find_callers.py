import struct
from dis_ufs import data, dis

def callers_of(target):
    res = []
    for off in range(0x1000, 0x19000, 4):
        w = struct.unpack_from('<I', data, off)[0]
        if (w >> 26) == 0x25:  # BL
            imm26 = w & 0x3ffffff
            if imm26 & 0x2000000:
                imm26 -= 0x4000000
            t = off + (imm26 << 2)
            if t == target:
                res.append(off)
    return res

c = callers_of(0x26bc)
print('BL callers of 0x26bc:', [hex(x) for x in c])
for a in c:
    print(f'--- context around {a:#x} ---')
    print(dis(a - 0x40, a + 0x50))
