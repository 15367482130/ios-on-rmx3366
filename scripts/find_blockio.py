import struct
from dis_ufs import dis, data, secs

# Dump pointer tables around 0x14c70..0x14d20 and 0x1a660..0x1a800
for base, end in [(0x14c70, 0x14d20), (0x1a660, 0x1a760)]:
    print(f'=== qwords {base:#x}..{end:#x} ===')
    for off in range(base, end, 8):
        val = struct.unpack_from('<Q', data, off)[0]
        print(f'{off:#x}: {val:#x}')

# BlockIo protocol template usually has Reset/ReadBlocks/WriteBlocks pointers
