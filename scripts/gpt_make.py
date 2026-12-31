import struct, zlib

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
head = bytearray(open(W + r'\gpt_head.bin', 'rb').read())
tail = bytearray(open(W + r'\gpt_tail.bin', 'rb').read())

BLK = 4096
HDR_OFF = 4096
ENT_OFF = 2 * BLK
ENT_CNT = 32
ENT_SZ = 128

DARWIN_FIRST = 25374720
DARWIN_LAST = 30617594
NEW_UD_LAST = DARWIN_FIRST - 1

TYPE_APFS = bytes.fromhex('ef57347c0000aa11aa1100306543ecac')
UNIQ_DARWIN = bytes.fromhex('ad5468fd0024c34f94fe290116858d68')  # placeholder fixed below
UNIQ_DARWIN = bytes.fromhex('ad5468fdaa24c34f94fe290116858d68')
NAME_DARWIN = 'darwin'

def find_entry(ents, name):
    for i in range(ENT_CNT):
        e = ents[i*ENT_SZ:(i+1)*ENT_SZ]
        if e[:16] == b'\0'*16:
            continue
        nm = e[56:128].decode('utf-16le', 'replace').split('\0')[0]
        if nm == name:
            return i
    return -1

ents = head[ENT_OFF:ENT_OFF + ENT_CNT*ENT_SZ]
ui = find_entry(ents, 'userdata')
assert ui >= 0, 'userdata not found'
u = ents[ui*ENT_SZ:(ui+1)*ENT_SZ]
uf, ul = struct.unpack_from('<QQ', u, 32)
print('userdata', ui, uf, ul)
assert uf <= NEW_UD_LAST < DARWIN_LAST <= ul

# find free slot
free = None
for i in range(ENT_CNT):
    if ents[i*ENT_SZ:i*ENT_SZ+16] == b'\0'*16:
        free = i
        break
assert free is not None
print('free slot', free)

# shrink userdata
u2 = bytearray(u)
struct.pack_into('<Q', u2, 40, NEW_UD_LAST)  # last_lba at offset 40
ents[ui*ENT_SZ:(ui+1)*ENT_SZ] = u2

# build darwin entry
d = bytearray(ENT_SZ)
d[0:16] = TYPE_APFS
d[16:32] = UNIQ_DARWIN
struct.pack_into('<QQQ', d, 32, DARWIN_FIRST, DARWIN_LAST, 0)
nm = NAME_DARWIN.encode('utf-16le')
assert len(nm) <= 72
d[56:56+len(nm)] = nm
ents[free*ENT_SZ:(free+1)*ENT_SZ] = d

ent_crc = zlib.crc32(bytes(ents)) & 0xffffffff
print('new entries crc %08x' % ent_crc)

def patch_hdr(buf, hdr_off):
    h = buf[hdr_off:hdr_off+92]
    hsize = struct.unpack_from('<I', h, 12)[0]
    ent_lba = struct.unpack_from('<Q', h, 72)[0]
    hdr = bytearray(buf[hdr_off:hdr_off+hsize])
    struct.pack_into('<I', hdr, 88, ent_crc)
    struct.pack_into('<I', hdr, 16, 0)
    c = zlib.crc32(bytes(hdr)) & 0xffffffff
    struct.pack_into('<I', hdr, 16, c)
    buf[hdr_off:hdr_off+hsize] = hdr
    return ent_lba, c

# primary
el, c1 = patch_hdr(head, HDR_OFF)
head[ENT_OFF:ENT_OFF+ENT_CNT*ENT_SZ] = ents
print('primary ent_lba', el, 'hdr crc %08x' % c1)
assert el == 2

# backup
b_hdr_off = 63 * BLK
h = tail[b_hdr_off:b_hdr_off+92]
b_ent_lba = struct.unpack_from('<Q', h, 72)[0]
print('backup ent_lba', b_ent_lba)
b_ent_off = (b_ent_lba - 62056384) * BLK
assert b_ent_off == 241664
tail[b_ent_off:b_ent_off+ENT_CNT*ENT_SZ] = ents
_, c2 = patch_hdr(tail, b_hdr_off)
print('backup hdr crc %08x' % c2)

open(W + r'\gpt_head_new.bin', 'wb').write(head)
open(W + r'\gpt_tail_new.bin', 'wb').write(tail)
print('written gpt_head_new.bin %d gpt_tail_new.bin %d' % (len(head), len(tail)))

# self verify
def guid(b):
    a, b2, c = struct.unpack_from('<IHH', b, 0)
    return '%08x-%04x-%04x-%s-%s' % (a, b2, c, b[8:10].hex(), b[10:16].hex())
for i in range(ENT_CNT):
    e = ents[i*ENT_SZ:(i+1)*ENT_SZ]
    if e[:16] == b'\0'*16: continue
    fl, ll, at = struct.unpack_from('<QQQ', e, 32)
    print(i, e[56:128].decode('utf-16le','replace').split('\0')[0], fl, ll, guid(e[:16]), guid(e[16:32]))