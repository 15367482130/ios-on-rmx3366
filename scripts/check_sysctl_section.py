import struct

itn = open('baseline/ios-on-rmx3366-exp-v1/itn-exp.bin', 'rb').read()
ksize = struct.unpack_from('<I', itn, 8 + 16)[0]
k = itn[32:32 + ksize]
ncmd = struct.unpack_from('<I', k, 16)[0]
off = 32
for i in range(ncmd):
    cmd, cmdsize = struct.unpack_from('<II', k, off)
    if cmd == 0x19:
        segname = k[off + 8:off + 24].rstrip(b'\0').decode()
        nsects = struct.unpack_from('<I', k, off + 64)[0]
        soff = off + 72
        for j in range(nsects):
            o = soff + j * 80
            sname = k[o:o + 16].rstrip(b'\0').decode()
            sg = k[o + 16:o + 32].rstrip(b'\0').decode()
            addr, size = struct.unpack_from('<QQ', k, o + 32)
            fo = struct.unpack_from('<I', k, o + 48)[0]
            flags = struct.unpack_from('<I', k, o + 64)[0]
            if fo <= 0x1fac60 < fo + size or 'sysctl' in sname.lower() or 'sysctl' in sg.lower():
                print(f'seg={sg} sec={sname} addr={addr:#x} size={size:#x} fileoff={fo:#x} flags={flags:#x}')
    off += cmdsize

# also check symbols / __PRELINK_INFO or LC_SYMTAB for _sysctl_set size
for target_fo in [0x1fac60, 0x1facd8]:
    print('fileoff', hex(target_fo))
