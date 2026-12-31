/*
 * Minimal GPT PartitionDxe for RMX3366 HakiOS loader.
 *
 * The stock alioth UEFI firmware volume exposes raw UFS BlockIo handles but
 * never publishes EFI_PARTITION_INFO_GUID handles, so xnuloader's block_start()
 * prints "ufs: no partition information in this UEFI" and publishes zero
 * partitions to the kernel; /dev/rufs_darwin never appears and var_store cannot
 * persist across reboots.
 *
 * This DXE reads the GPT on raw UFS LUN 0, and for the partition named "darwin"
 * (APFS type GUID + our device's unique GUID, carved from the end of userdata)
 * creates a child handle carrying:
 *   - EFI_BLOCK_IO_PROTOCOL (logical=1, forwards with start_lba offset)
 *   - EFI_PARTITION_INFO_PROTOCOL (type 2 = GPT)
 *   - EFI_DEVICE_PATH_PROTOCOL (parent path + HardDrive media node + End)
 *
 * That is exactly the interface OnePlus 8's UEFI supplies to the same xnuloader.
 */
#include <stdint.h>
#include <stddef.h>
#include "efi.h"

#define EFIAPI
#define PACKED __attribute__((packed))

typedef struct PACKED {
    uint8_t type, subtype;
    uint16_t length;
} dp_hdr;

typedef struct PACKED {
    dp_hdr hdr;
    uint32_t partition_number;
    uint64_t partition_start;
    uint64_t partition_size;
    uint8_t partition_format;
    uint8_t signature[16];
    uint8_t mbr_type;
    uint8_t signature_type;
} dp_harddrive;

typedef struct PACKED {
    uint8_t type, subtype;
    uint16_t length;
} dp_end;

typedef efi_status (EFIAPI *install_multi_fn)(efi_handle *handle, ...);

static const efi_guid blk_guid = { 0x964e5b21, 0x6459, 0x11d2, { 0x8e,0x39,0x00,0xa0,0xc9,0x69,0x72,0x3b } };
static const efi_guid part_guid = { 0x8cf2f62c, 0xbc9b, 0x4821, { 0x80,0x8d,0xec,0x9e,0xc4,0x21,0xa1,0xa0 } };
static const efi_guid dp_guid = { 0x09576e91, 0x6d3f, 0x11d2, { 0x8e,0x39,0x00,0xa0,0xc9,0x69,0x72,0x3b } };

static const efi_guid apfs_type = { 0x7c3457ef, 0x0000, 0x11aa, { 0xaa,0x11,0x00,0x30,0x65,0x43,0xec,0xac } };
static const efi_guid darwin_uniq = { 0xfd6854ad, 0x24aa, 0x4fc3, { 0x94,0xfe,0x29,0x01,0x16,0x85,0x8d,0x68 } };

static const char16 darwin_name[36] = {
    'd','a','r','w','i','n',0
};

static efi_block_media child_media;
static efi_block_io child_bio;
static efi_partition_info child_info;
static uint8_t child_dp[1024];

static efi_block_io *parent_bio;
static uint64_t parent_start_lba;

static efi_status EFIAPI child_read(efi_block_io *self, uint32_t mid, uint64_t lba, uint64_t size, void *buf)
{
    (void)self;
    return parent_bio->read_blocks(parent_bio, mid, lba + parent_start_lba, size, buf);
}

static efi_status EFIAPI child_write(efi_block_io *self, uint32_t mid, uint64_t lba, uint64_t size, void *buf)
{
    (void)self;
    return parent_bio->write_blocks(parent_bio, mid, lba + parent_start_lba, size, buf);
}

static efi_status EFIAPI child_flush(efi_block_io *self)
{
    (void)self;
    return parent_bio->flush_blocks(parent_bio);
}

static int mem_cmp(const void *a, const void *b, unsigned n)
{
    const uint8_t *x = (const uint8_t *)a, *y = (const uint8_t *)b;
    for (unsigned i = 0; i < n; i++) if (x[i] != y[i]) return 1;
    return 0;
}
static void mem_cpy(void *d, const void *s, unsigned n)
{
    uint8_t *x = (uint8_t *)d; const uint8_t *y = (const uint8_t *)s;
    for (unsigned i = 0; i < n; i++) x[i] = y[i];
}
static void mem_set(void *d, int v, unsigned n)
{
    uint8_t *x = (uint8_t *)d;
    for (unsigned i = 0; i < n; i++) x[i] = (uint8_t)v;
}


struct gpt_header {
    uint8_t signature[8];       /* "EFI PART" */
    uint32_t revision;
    uint32_t header_size;
    uint32_t crc32;
    uint32_t reserved;
    uint64_t current_lba;
    uint64_t backup_lba;
    uint64_t first_usable_lba;
    uint64_t last_usable_lba;
    uint8_t disk_guid[16];
    uint64_t entries_lba;
    uint32_t num_entries;
    uint32_t entry_size;
    uint32_t entries_crc32;
};

struct gpt_entry {
    uint8_t type_guid[16];
    uint8_t uniq_guid[16];
    uint64_t first_lba;
    uint64_t last_lba;
    uint64_t attributes;
    uint16_t name[36];
};

efi_status EFIAPI efi_main(void *image, efi_system_table *st)
{
    efi_boot_services *bs = st->bs;
    efi_handle *handles = NULL;
    uint64_t count = 0;
    efi_status rc;
    uint8_t *sector = NULL;
    uint8_t *entries = NULL;
    uint64_t nentries = 0;
    uint32_t esize = 0;

    (void)image;

    rc = bs->allocate_pool(EfiLoaderData, 65536, (void **)&sector);
    if (EFI_ERROR(rc)) return rc;

    /* Locate the raw UFS BlockIo handle whose GPT header is valid */
    rc = bs->locate_handle_buffer(ByProtocol, &blk_guid, NULL, &count, &handles);
    if (EFI_ERROR(rc)) return rc;

    for (uint64_t i = 0; i < count; i++) {
        efi_block_io *bio = NULL;
        efi_device_path *dp = NULL;
        if (EFI_ERROR(bs->handle_protocol(handles[i], &blk_guid, (void **)&bio))) continue;
        if (bio->media == NULL || bio->media->logical || bio->media->block_size != 4096) continue;
        if (EFI_ERROR(bs->handle_protocol(handles[i], &dp_guid, (void **)&dp))) continue;

        rc = bio->read_blocks(bio, bio->media->media_id, 1, 4096, sector);
        if (EFI_ERROR(rc)) continue;
        struct gpt_header *g = (struct gpt_header *)sector;
        if (g->signature[0] != 'E' || g->signature[1] != 'F' || g->signature[2] != 'I' ||
            g->signature[3] != ' ' || g->signature[4] != 'P' || g->signature[5] != 'A' ||
            g->signature[6] != 'R' || g->signature[7] != 'T') continue;
        if (g->entries_lba == 0 || g->num_entries == 0 || g->entry_size < sizeof(struct gpt_entry)) continue;

        nentries = g->num_entries;
        esize = g->entry_size;
        uint64_t ebytes = nentries * esize;
        if (ebytes > 65536) continue;
        rc = bio->read_blocks(bio, bio->media->media_id, g->entries_lba, ebytes, sector);
        if (EFI_ERROR(rc)) continue;
        entries = sector;

        for (uint64_t e = 0; e < nentries; e++) {
            struct gpt_entry *pe = (struct gpt_entry *)(entries + e * esize);
            if (pe->type_guid[0] == 0 && pe->uniq_guid[0] == 0) continue;
            int nmatch = 1;
            for (int k = 0; k < 6; k++) {
                if (pe->name[k] != darwin_name[k]) { nmatch = 0; break; }
            }
            if (!nmatch || pe->name[6] != 0) continue;
            if (mem_cmp(pe->type_guid, &apfs_type, 16) != 0) continue;
            if (mem_cmp(pe->uniq_guid, &darwin_uniq, 16) != 0) continue;
            if (pe->first_lba < g->first_usable_lba || pe->last_lba > g->last_usable_lba) continue;

            parent_bio = bio;
            parent_start_lba = pe->first_lba;

            child_media = *bio->media;
            child_media.logical = 1;
            child_media.read_only = 0;
            child_media.last_block = pe->last_lba - pe->first_lba;

            child_bio.revision = bio->revision;
            child_bio.media = &child_media;
            child_bio.reset = bio->reset;
            child_bio.read_blocks = child_read;
            child_bio.write_blocks = child_write;
            child_bio.flush_blocks = child_flush;

            child_info.revision = 0x00010000;
            child_info.type = 2;             /* GPT */
            child_info.system = 0;
            mem_set(child_info.reserved, 0, sizeof(child_info.reserved));
            mem_cpy(&child_info.type_guid, pe->type_guid, 16);
            mem_cpy(&child_info.unique_guid, pe->uniq_guid, 16);
            child_info.start_lba = pe->first_lba;
            child_info.end_lba = pe->last_lba;
            child_info.attributes = pe->attributes;
            for (int k = 0; k < 36; k++) child_info.name[k] = pe->name[k];

            /* child device path = parent path + HardDrive media DP + End */
            uint64_t pbytes = 0;
            const uint8_t *p = (const uint8_t *)dp;
            for (;;) {
                dp_hdr h = *(const dp_hdr *)p;
                pbytes += h.length;
                if (h.type == 0x7f && h.subtype == 0xff) break;
                if (h.length < 4) { pbytes = 0; break; }
                p += h.length;
            }
            if (pbytes == 0 || pbytes + sizeof(dp_harddrive) + sizeof(dp_end) > sizeof(child_dp)) continue;
            mem_cpy(child_dp, dp, pbytes);
            dp_harddrive *hd = (dp_harddrive *)(child_dp + pbytes);
            hd->hdr.type = 1;
            hd->hdr.subtype = 1;
            hd->hdr.length = (uint16_t)sizeof(dp_harddrive);
            hd->partition_number = (uint32_t)(e + 1);
            hd->partition_start = pe->first_lba;
            hd->partition_size = pe->last_lba - pe->first_lba + 1;
            hd->partition_format = 0;
            mem_set(hd->signature, 0, 16);
            hd->mbr_type = 0x01;
            hd->signature_type = 0x02;
            dp_end *end = (dp_end *)(child_dp + pbytes + sizeof(dp_harddrive));
            end->type = 0x7f;
            end->subtype = 0xff;
            end->length = 4;

            efi_handle child = NULL;
            install_multi_fn install = (install_multi_fn)bs->install_multiple_protocol_interfaces;
            rc = install(&child,
                &blk_guid, (void *)&child_bio,
                &part_guid, (void *)&child_info,
                &dp_guid, (void *)child_dp,
                (void *)0);
            return rc;
        }
    }
    return 0;
}
