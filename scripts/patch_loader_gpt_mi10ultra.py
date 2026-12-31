#!/usr/bin/env python3
"""Port the GPT fallback (docs/HISTORY.md §46/§50) to the working mi10ultra
loader fork, including the darwin write-permission check needed for var_store
persistence.

Based on ios-on-rmx3366/tools/loader/patch_loader_gpt_fallback.py, adapted to:
  - this older fork's block_start() / block_bios[] / block_poll() layout;
  - read only unit 0 (the carved GPT and darwin partition live on LUN0;
    avoids §47's hang from reading every raw LUN during boot);
  - mirror block_is_darwin()'s six checks so block_write_part is set when
    UEFI publishes no EFI_PARTITION_INFO_GUID handles.
"""
import io, os, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(__file__), 'umi-fixes', 'devices', 'xiaomi-mi-10', 'loader', 'loader.c')
DST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), 'mi_build', 'loader.c')
s = io.open(SRC, encoding='utf-8').read()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    assert c == n, f'anchor count {c} != {n}: {old[:90]!r}'
    s = s.replace(old, new, n)

# 1) per-partition unit base for the mailbox path (zero for UEFI-published parts)
rep('static efi_block_io *block_bios[BLOCK_MAX_PARTS];\n',
    'static efi_block_io *block_bios[BLOCK_MAX_PARTS];\n'
    'static uint64_t block_bios_base[BLOCK_MAX_PARTS];  /* GPT fallback: unit LBA of partition start */\n')

# 2) mailbox read/write: add unit LBA base
rep('bio->write_blocks(bio, bio->media->media_id, lba, bytes, block_buffer)',
    'bio->write_blocks(bio, bio->media->media_id, lba + block_bios_base[part], bytes, block_buffer)')
rep('bio->read_blocks(bio, bio->media->media_id, lba, bytes, block_buffer)',
    'bio->read_blocks(bio, bio->media->media_id, lba + block_bios_base[part], bytes, block_buffer)', 2)

# 3) name the units struct so fallback and block_start share the type
rep('''\tstatic const efi_guid dp_guid = EFI_DEVICE_PATH_GUID;
\tstatic struct {
\t\tefi_block_io *bio;
\t\tconst efi_device_path *path;
\t\tuint64_t path_bytes;
\t\tuint8_t lun;
\t} units[BLOCK_MAX_UNITS];
''', '''\tstatic const efi_guid dp_guid = EFI_DEVICE_PATH_GUID;
\tstatic struct block_unit units[BLOCK_MAX_UNITS];
''')

# 4) insert fallback helper before block_start()
FALLBACK = r'''struct block_unit {
    efi_block_io *bio;
    const efi_device_path *path;
    uint64_t path_bytes;
    uint8_t lun;
};

/*
 * GPT fallback (HISTORY §46/§50): this UEFI publishes raw UFS LUNs but no
 * EFI_PARTITION_INFO_GUID handles, so block_start() would leave part[] with
 * only unit0/unit1 and no darwin partition. Parse the GPT on LUN0 ourselves
 * and publish its entries exactly as UEFI would have.
 */
static void
block_gpt_fallback(struct block_unit *units, uint64_t nunits)
{
    static const uint8_t gpt_magic[8] = {'E','F','I',' ','P','A','R','T'};
    static const efi_guid dtype = BLOCK_DARWIN_TYPE, duniq = BLOCK_DARWIN_UNIQ;
    uint8_t *buf = (uint8_t *)(uintptr_t)ufs_buffer;

    if (nunits == 0) return;
    for (uint64_t u = 0; u < 1 && u < nunits; u++) {
        efi_block_io *bio = units[u].bio;
        uint64_t bs, entries_lba, count, size, bytes, read;
        uint8_t header[512];
        uint32_t hsz, hcrc, ecrc;

        if (bio == NULL || bio->media == NULL) continue;
        bs = bio->media->block_size;
        if (bs < 512 || bs > sizeof(ufs_buffer) ||
            EFI_ERROR(bio->read_blocks(bio, bio->media->media_id, 1, bs, buf))) continue;
        if (memcmp(buf, gpt_magic, 8) != 0) continue;
        memcpy(header, buf, sizeof(header));
        hsz = *(uint32_t *)(header + 12);
        hcrc = *(uint32_t *)(header + 16);
        entries_lba = *(uint64_t *)(header + 72);
        count = *(uint32_t *)(header + 80);
        size = *(uint32_t *)(header + 84);
        ecrc = *(uint32_t *)(header + 88);
        if (hsz < 92 || hsz > sizeof(header) || size < 128 || count == 0 ||
            count * size > sizeof(ufs_buffer)) continue;
        *(uint32_t *)(header + 16) = 0;
        if (ufs_crc32(header, hsz) != hcrc) continue;
        bytes = count * size;
        read = (bytes + bs - 1) / bs * bs;
        if (read > sizeof(ufs_buffer) ||
            EFI_ERROR(bio->read_blocks(bio, bio->media->media_id, entries_lba, read, buf))) continue;
        if (ufs_crc32(buf, bytes) != ecrc) continue;
        print("ufs: GPT fallback: unit %u: %d entries, table crc right\n", u, count);
        for (uint64_t e = 0; e < count; e++) {
            const uint8_t *ent = buf + e * size;
            struct loader_block_part *bp;
            uint64_t first, last;
            unsigned n;
            int any = 0;

            for (unsigned i = 0; i < 16; i++) any |= ent[i];
            if (!any) continue;
            first = *(uint64_t *)(ent + 32);
            last  = *(uint64_t *)(ent + 40);
            if (last < first) continue;
            if (block_shared.parts + 2 >= BLOCK_MAX_PARTS) break;
            bp = &block_shared.part[block_shared.parts];
            for (n = 0; n + 1 < sizeof(bp->name) && n < 36; n++) {
                uint16_t c = (uint16_t)(ent[56 + n * 2] | (ent[57 + n * 2] << 8));
                bp->name[n] = (c != 0 && c < 0x80) ? (char)c : 0;
                if (c == 0) break;
            }
            bp->name[n] = 0;
            if (bp->name[0] == 0) continue;

            bp->block_size = (uint32_t)bs;
            bp->blocks = last - first + 1;
            bp->start_lba = first;
            bp->unit = (uint16_t)u;
            bp->lun = units[u].lun;
            bp->flags = 0;
            block_bios[block_shared.parts] = bio;
            block_bios_base[block_shared.parts] = first;
            print("ufs: GPT fallback: part %s: lba %d..%d on unit %u\n", bp->name, first, last, u);
            /* mirror block_is_darwin() so var_store writes are served */
            if (block_write_requested && str_eq(bp->name, "darwin") &&
                memcmp(ent, &dtype, 16) == 0 && memcmp(ent + 16, &duniq, 16) == 0 &&
                first == BLOCK_DARWIN_FIRST && last == BLOCK_DARWIN_LAST &&
                bs == 4096 && u == 0 && !bio->media->read_only) {
                block_write_part = (int)block_shared.parts;
                print("ufs: darwin (LBA %d..%d of unit 0): its blocks from %d on may be written this run\n",
                    first, last, BLOCK_WRITE_FIRST);
            }
            block_shared.parts++;
        }
    }
}

'''
rep('static void\nblock_start(void)\n', FALLBACK + 'static void\nblock_start(void)\n')

# 5) part_guid failure -> GPT fallback, then continue to publish units/native
rep('''\tif (EFI_ERROR(BS->locate_handle_buffer(ByProtocol, &part_guid, NULL, &count, &handles))) {
\t\tprint("ufs: no partition information: the block service is off\\n");
\t\treturn;
\t}
''', '''\tif (EFI_ERROR(BS->locate_handle_buffer(ByProtocol, &part_guid, NULL, &count, &handles))) {
\t\tprint("ufs: no partition information: the block service is off; trying the GPT fallback\\n");
\t\tblock_gpt_fallback(units, nunits);
\t\tgoto after_partitions;
\t}
''')

# 6) label after the UEFI partition loop
rep('\tBS->free_pool(handles);\n\t/* darwin as a file of userdata:',
    '\tBS->free_pool(handles);\n\tafter_partitions:\n\t/* darwin as a file of userdata:')

os.makedirs(os.path.dirname(DST), exist_ok=True)
io.open(DST, 'w', encoding='utf-8', newline='\n').write(s)
print('patched ->', DST, len(s), 'bytes')
