import struct, os
BASE = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'


def info(name, b, off=0):
    m = b[off:off+4]
    if m == b'\xcf\xfa\xed\xfe':
        magic = 'MH_MAGIC_64'
    elif m == b'\xfe\xed\xfa\xcf':
        magic = 'MH_CIGAM_64'
    else:
        print(name, 'not macho at', off, m.hex())
        return
    cputype, cpusub, filetype, ncmds, sizeofcmds, flags, reserved = struct.unpack_from('<7I', b, off+4)
    print(name, 'len', len(b), magic, 'cpu', hex(cputype), hex(cpusub), 'filetype', filetype, 'ncmds', ncmds, 'flags', hex(flags))
    o = off + 32
    for i in range(ncmds):
        cmd, cmdsz = struct.unpack_from('<2I', b, o)
        if cmd == 0x19:
            seg = b[o+8:o+24].split(b'\0')[0].decode('latin1')
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<4Q', b, o+24)
            print('  LC_SEGMENT_64', seg, 'vmaddr', hex(vmaddr), 'vmsize', hex(vmsize), 'fileoff', hex(fileoff), 'filesize', hex(filesize))
        o += cmdsz


exp = open(os.path.join(BASE, 'baseline', 'ios-on-rmx3366-exp-v1', 'itn-exp.bin'), 'rb').read()
e = exp.find(b'\xcf\xfa\xed\xfe')
print('exp kernel macho at', hex(e))
info('itn-exp kernel', exp[e:])
info('new kernel', open(os.path.join(BASE, 'work', 'mach-native-write'), 'rb').read())
info('prebuilt', open(os.path.join(BASE, 'work', 'upstream', 'prebuilt', 'mach.development.bcm2837'), 'rb').read())
