import struct
from dis_ufs import data, dis

print('=== 0x26b0..0x26c0 ===')
print(dis(0x26b0, 0x26c0))

# search all qwords / words in binary equal to 0x26b8/0x26bc/0x26b4
for val in (0x26b4, 0x26b8, 0x26bc):
    needle = struct.pack('<Q', val)
    pos = []
    s = 0
    while True:
        i = data.find(needle, s)
        if i < 0: break
        pos.append(hex(i)); s = i + 1
    print(f'qword refs to {val:#x}: {pos}')
    # adrp+add via add imm
    imm = val & 0xfff
    print(f'  low12={imm:#x}')

print('=== dis 0x123c..0x1320 ===')
print(dis(0x123c, 0x1320))
