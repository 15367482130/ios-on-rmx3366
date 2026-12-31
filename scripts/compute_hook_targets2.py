import struct, re

b = open('loader_logfix.efi', 'rb').read()


def w(va):
    return struct.unpack_from('<I', b, va - 0xa1000000 - 0x1000 + 0x400)[0]


def adrp_page(a):
    x = w(a)
    imm = (((x >> 5) & 0x7ffff) << 2) | ((x >> 29) & 3)
    if imm & (1 << 20):
        imm -= 1 << 21
    return (x & 31), (a & ~0xfff) + (imm << 12)


def str_target(str_va, name):
    wt = w(str_va)
    rn = (wt >> 5) & 31
    imm12 = (wt >> 10) & 0xfff
    sz = 1 << ((wt >> 30) & 3)  # access size for alignment offset scale
    # find last adrp for rn
    for a in range(str_va - 32, str_va, 4):
        x = w(a)
        if (x & 0x9f000000) == 0x90000000 and (x & 31) == rn:
            _, page = adrp_page(a)
            # check if any add rn, rn between a and str_va modifies rn
            cur = page
            for m in range(a + 4, str_va, 4):
                wm = w(m)
                if (wm & 0xffc00000) == 0x91000000 and (wm & 31) == rn and ((wm >> 5) & 31) == rn:
                    cur += (wm >> 10) & 0xfff
            addr = cur + imm12 * sz
            print(f'{name}: str at {str_va:#x} -> [{cur:#x} + {imm12*sz}] = {addr:#x} (aligned8={addr%8==0})')
            return addr


def cstr(va):
    o = va - 0xa1000000 - 0xd000 + 0xb600
    return b[o:b.index(b'\0', o)].decode('latin1', 'replace')


sd = str_target(0xa1007844, 'staged_data')
sl = str_target(0xa1007860, 'staged_len')

for a in range(0xa1004e00, 0xa1004eb0, 4):
    x = w(a)
    if (x & 0x9f000000) == 0x90000000 and (x & 31) == 1:
        _, page = adrp_page(a)
        for m in range(a + 4, a + 20, 4):
            wm = w(m)
            if (wm & 0xffc00000) == 0x91000000 and (wm & 31) == 1 and ((wm >> 5) & 31) == 1:
                nm = cstr(page + ((wm >> 10) & 0xfff))
                print(f'x1 string before {a:#x}: {nm}')
