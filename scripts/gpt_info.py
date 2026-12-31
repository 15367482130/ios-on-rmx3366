import struct, sys, zlib

W = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work'
head = open(W + r'\gpt_head.bin', 'rb').read()
tail = open(W + r'\gpt_tail.bin', 'rb').read()

def parse_hdr(buf, off):
    h = buf[off:off+92]
    magic, rev, hsize, crc, res, cur, alt, first, last = struct.unpack_from('<8sIIIIQQQQ', h, 0)
    disk_guid = h[56:72]
    ent_lba, ent_cnt, ent_sz, ent_crc = struct.unpack_from('<QIII', h, 72)
    hdr = bytearray(h[:hsize])
    stored = struct.unpack_from('<I', hdr, 16)[0]
    struct.pack_into('<I', hdr, 16, 0)
    calc = zlib.crc32(bytes(hdr)) & 0xffffffff
    return dict(magic=magic, rev=rev, hsize=hsize, crc=stored, crc_ok=(stored == calc), cur=cur, alt=alt,
                first=first, last=last, disk_guid=disk_guid.hex(), ent_lba=ent_lba, ent_cnt=ent_cnt,
                ent_sz=ent_sz, ent_crc=ent_crc, raw=h)

def parse_entries(buf, ent_lba, cnt, sz, base_lba):
    ents = []
    off = base_lba + 0  # buffer offset where entries start
    for i in range(cnt):
        e = buf[off + i*sz: off + (i+1)*sz]
        tg = e[:16]
        ug = e[16:32]
        flba, llba, attr = struct.unpack_from('<QQQ', e, 32)
        name = e[56:128].decode('utf-16le', 'replace').split('\0')[0]
        if tg == b'\0'*16:
            continue
        def guid(b):
            a, b2, c = struct.unpack_from('<IHH', b, 0)
            return '%08x-%04x-%04x-%s-%s' % (a, b2, c, b[8:10].hex(), b[10:16].hex())
        ents.append(dict(idx=i, name=name, type=guid(tg), guid=guid(ug), first=flba, last=llba, attr=attr))
    return ents

h1 = parse_hdr(head, 4096)
print('PRIMARY magic', h1['magic'], 'crc_ok', h1['crc_ok'], 'cur', h1['cur'], 'alt', h1['alt'], 'first', h1['first'], 'last', h1['last'])
print('  ent_lba', h1['ent_lba'], 'cnt', h1['ent_cnt'], 'sz', h1['ent_sz'], 'ent_crc %08x' % h1['ent_crc'])
# entries location: ent_lba in 4096-blocks relative to buffer start (buffer starts at LBA0)
ent_off = h1['ent_lba'] * 4096
entbytes = head[ent_off: ent_off + h1['ent_cnt'] * h1['ent_sz']]
print('  entries crc calc %08x' % (zlib.crc32(entbytes) & 0xffffffff))
ents = parse_entries(head[ent_off:], 0, h1['ent_cnt'], h1['ent_sz'], 0)
print('  entries used:', len(ents), 'max idx', max(e['idx'] for e in ents))
for e in sorted(ents, key=lambda x: x['first']):
    print('   %3d %-20s %6d..%-8d (%8d blk) %s' % (e['idx'], e['name'], e['first'], e['last'], e['last']-e['first']+1, e['type']))

# backup
hb_off = 63 * 4096
hb = parse_hdr(tail, hb_off)
print('BACKUP magic', hb['magic'], 'crc_ok', hb['crc_ok'], 'cur', hb['cur'], 'alt', hb['alt'], 'first', hb['first'], 'last', hb['last'], 'ent_lba', hb['ent_lba'])
bent_off = (hb['ent_lba'] - 62056384) * 4096
print('backup entries offset in tail:', bent_off, 'crc calc %08x' % (zlib.crc32(tail[bent_off:bent_off+hb['ent_cnt']*hb['ent_sz']]) & 0xffffffff))
bents = parse_entries(tail[bent_off:], 0, hb['ent_cnt'], hb['ent_sz'], 0)
print('backup entries identical to primary:', [(e['idx'], e['name'], e['first'], e['last']) for e in bents] == [(e['idx'], e['name'], e['first'], e['last']) for e in ents])
# pmbr check
print('LBA0 first bytes', head[:16].hex(), 'sig55aa', head[510:512].hex())
# darwin target containment
for e in ents:
    if e['first'] <= 25374720 <= e['last'] or e['first'] <= 30617594 <= e['last']:
        print('TARGET inside:', e['name'], e['first'], e['last'])