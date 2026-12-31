import struct

def info(path):
    b = open(path, 'rb').read()
    e = struct.unpack_from('<I', b, 0x3c)[0]
    co = e + 4
    n = struct.unpack_from('<H', b, co + 2)[0]
    osz = struct.unpack_from('<H', b, co + 16)[0]
    opt = co + 20
    magic = struct.unpack_from('<H', b, opt)[0]
    ep = struct.unpack_from('<I', b, opt + 16)[0]
    base = struct.unpack_from('<Q', b, opt + 24)[0]
    soh = struct.unpack_from('<I', b, opt + 60)[0]
    soi = struct.unpack_from('<I', b, opt + 56)[0]
    print(path, 'len', len(b), 'nsections', n, 'SizeOfHeaders', hex(soh),
          'SizeOfImage', hex(soi), 'EntryRVA', hex(ep), 'EntryVA', hex(base + ep))
    for i in range(n):
        o = opt + osz + i * 40
        nm = b[o:o + 8].rstrip(b'\0').decode()
        vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
        ch = struct.unpack_from('<I', b, o + 36)[0]
        print(f'  {nm:8s} VA={va:#x} vsize={vs:#x} raw={rp:#x} rsize={rs:#x} ch={ch:#x}')

info(r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/loader_logfix.efi')
info(r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/hook.efi')
