/* Binary append for the verified 79872-byte loader_logfix.efi.
 * Hooks block_start()'s "no partition information: the block service is off"
 * branch (0xa100a0c4) and publishes the carved darwin GPT partition using the
 * raw UFS EFI_BLOCK_IO from units[], with a shifted BlockIo wrapper so
 * block_poll() needs no modification.
 *
 * All working-loader globals are addressed as LINK_VA + slide, where slide is
 * computed from the PC of the `adr` instruction (HKOS_ENTRY_VA is kept in sync
 * with that instruction's link VA by build_hook_auto.py).
 */
#include <stdint.h>

#define HKOS_ENTRY_VA       0xa1770040ULL
#define GLOBAL_UNITS        0xa176a000ULL   /* 32B each: +0 bio, +0x18 lun */
#define GLOBAL_BLOCK_BIOS   0xa176a200ULL
#define GLOBAL_BUF          0xa1221000ULL   /* block_shared.buffer */
#define GLOBAL_BLOCK_ENABLED 0xa1651090ULL
#define GLOBAL_WRITE_REQ    0xa1651088ULL
#define GLOBAL_WRITE_PART   0xa1011080ULL
#define GLOBAL_WP_PLUS_ONE  0xa1653020ULL
#define GLOBAL_WRITE_FIRST  0xa1653028ULL
#define PRINT_FN            0xa1003008ULL
#define DARWIN_FIRST        25374720ULL
#define DARWIN_LAST         30617594ULL
#define BLOCK_WRITE_FIRST   2042368ULL

typedef uint64_t efi_status;
typedef struct efi_bio {
    uint64_t revision;
    void *media;
    void *reset;
    efi_status (*read_blocks)(struct efi_bio *, uint32_t, uint64_t, uint64_t, void *);
    efi_status (*write_blocks)(struct efi_bio *, uint32_t, uint64_t, uint64_t, void *);
    efi_status (*flush_blocks)(struct efi_bio *);
} efi_bio;

struct shifted_bio {
    efi_bio bio;
    efi_bio *orig;
    uint64_t first_lba;
};

static struct shifted_bio g_shifted;
static const char msg_start[] = "HKOS GPT fallback: scanning raw units\n";
static const char msg_diag[]  = "HKOS: unit %u lba %d r=%x magic=%x hcrc=%x ecrc=%x\n";
static const char msg_found[] = "HKOS GPT fallback: darwin LBA %d..%d on unit %u, writes on\n";
static const char msg_fail[]  = "HKOS GPT fallback: no valid GPT / darwin found\n";

static uint64_t slide;

static void *g(uint64_t link_va)
{
    return (void *)(link_va + slide);
}

static int mem_eq(const void *a, const void *b, unsigned n)
{
    const uint8_t *x = (const uint8_t *)a, *y = (const uint8_t *)b;
    for (unsigned i = 0; i < n; i++) if (x[i] != y[i]) return 0;
    return 1;
}

static uint32_t crc32_ieee(const uint8_t *p, uint64_t n)
{
    uint32_t c = 0xffffffffU;
    for (uint64_t i = 0; i < n; i++) {
        c ^= p[i];
        for (int k = 0; k < 8; k++)
            c = (c >> 1) ^ (0xedb88320U & (uint32_t)-(int32_t)(c & 1));
    }
    return c ^ 0xffffffffU;
}

static efi_status shifted_read(efi_bio *self, uint32_t mid, uint64_t lba, uint64_t size, void *buf)
{
    struct shifted_bio *sh = (struct shifted_bio *)((uint8_t *)self - 0);
    return sh->orig->read_blocks(sh->orig, mid, lba + sh->first_lba, size, buf);
}

static efi_status shifted_write(efi_bio *self, uint32_t mid, uint64_t lba, uint64_t size, void *buf)
{
    struct shifted_bio *sh = (struct shifted_bio *)self;
    return sh->orig->write_blocks(sh->orig, mid, lba + sh->first_lba, size, buf);
}

static efi_status shifted_flush(efi_bio *self)
{
    struct shifted_bio *sh = (struct shifted_bio *)self;
    return sh->orig->flush_blocks ? sh->orig->flush_blocks(sh->orig) : 0;
}

typedef void (*print_fn)(const char *, ...);

/* Capture x20 (&block_shared) and x28 (nunits) in the very first instructions,
 * before clang's prologue can touch them, then tail-call the C body. */
__attribute__((naked)) void hkos_gpt_fallback(void)
{
    asm volatile(
        "mov x1, x28\n"
        "mov x0, x20\n"
        "b hkos_inner\n"
    );
}

void hkos_inner(void *block_shared, uint64_t nunits)
{
    uint64_t pc;
    asm volatile("adr %0, ." : "=r"(pc));
    slide = pc - HKOS_ENTRY_VA;

    print_fn pr = (print_fn)g(PRINT_FN);
    static const uint8_t magic[8] = {'E','F','I',' ','P','A','R','T'};
    static const uint8_t apfs_type[16] = {
        0xef,0x57,0x34,0x7c,0x00,0x00,0xaa,0x11,
        0xaa,0x11,0x00,0x30,0x65,0x43,0xec,0xac };
    static const uint8_t darwin_uniq[16] = {
        0xad,0x54,0x68,0xfd,0xaa,0x24,0xc3,0x4f,
        0x94,0xfe,0x29,0x01,0x16,0x85,0x8d,0x68 };

    pr(msg_start);
    if (nunits > 8) nunits = 8;
    uint8_t *buf = (uint8_t *)g(GLOBAL_BUF);
    struct block_unit { efi_bio *bio; uint64_t pad[2]; uint8_t lun; };
    struct block_unit *units = (struct block_unit *)g(GLOBAL_UNITS);

    for (uint64_t u = 0; u < nunits; u++) {
        efi_bio *orig = units[u].bio;
        if (orig == (void *)0 || orig->read_blocks == (void *)0) continue;

        /* try 4K logical blocks (LBA1), then 512B logical blocks (LBA8) */
        uint64_t lba = 1;
        efi_status r = orig->read_blocks(orig, 0, 1, 4096, buf);
        if (r != 0 || mem_eq(buf, magic, 8) == 0) {
            r = orig->read_blocks(orig, 0, 8, 512, buf);
            lba = 8;
        }
        uint32_t mg = (uint32_t)(buf[0] | buf[1] << 8 | buf[2] << 16 | buf[3] << 24);
        uint32_t hcrc = 0, ecrc = 0;
        if (r != 0 || mem_eq(buf, magic, 8) == 0) {
            pr(msg_diag, u, lba, r, mg, 0, 0);
            continue;
        }
        uint8_t hdr[92];
        for (unsigned i = 0; i < 92; i++) hdr[i] = buf[i];
        uint32_t hsz = *(uint32_t *)(hdr + 12);
        hcrc = *(uint32_t *)(hdr + 16);
        uint64_t entries_lba = *(uint64_t *)(hdr + 72);
        uint32_t count = *(uint32_t *)(hdr + 80);
        uint32_t esize = *(uint32_t *)(hdr + 84);
        ecrc = *(uint32_t *)(hdr + 88);
        if (hsz < 92 || hsz > sizeof(hdr) || esize != 128 || count == 0 ||
            count * esize > 65536) { pr(msg_diag, u, lba, r, mg, hcrc, 0); continue; }
        *(uint32_t *)(hdr + 16) = 0;
        if (crc32_ieee(hdr, hsz) != hcrc) { pr(msg_diag, u, lba, r, mg, hcrc, 0); continue; }
        if (orig->read_blocks(orig, 0, entries_lba, count * 128, buf) != 0 ||
            crc32_ieee(buf, count * esize) != ecrc) {
            pr(msg_diag, u, lba, r, mg, hcrc, ecrc); continue;
        }
        pr(msg_diag, u, lba, r, mg, hcrc, ecrc);

        uint64_t first = 0, last = 0;
        int found = 0;
        for (uint32_t e = 0; e < count; e++) {
            const uint8_t *ent = buf + e * esize;
            int any = 0;
            for (unsigned i = 0; i < 16; i++) any |= ent[i];
            if (!any) continue;
            char name[36];
            for (unsigned k = 0; k < 36; k++) {
                uint16_t c = (uint16_t)(ent[56 + k * 2] | (ent[57 + k * 2] << 8));
                name[k] = (c != 0 && c < 0x80) ? (char)c : 0;
                if (c == 0) break;
            }
            if (!mem_eq(name, "darwin", 7)) continue;
            pr(msg_start);  /* marker: found a darwin-named entry */
            if (!mem_eq(ent, apfs_type, 16) || !mem_eq(ent + 16, darwin_uniq, 16)) continue;
            first = *(uint64_t *)(ent + 32);
            last  = *(uint64_t *)(ent + 40);
            if (first == DARWIN_FIRST && last == DARWIN_LAST) found = 1;
            break;
        }
        if (!found) continue;

        g_shifted.bio.revision = orig->revision;
        g_shifted.bio.media = orig->media;
        g_shifted.bio.reset = orig->reset;
        g_shifted.bio.read_blocks = shifted_read;
        g_shifted.bio.write_blocks = shifted_write;
        g_shifted.bio.flush_blocks = shifted_flush;
        g_shifted.orig = orig;
        g_shifted.first_lba = first;

        uint8_t *part = (uint8_t *)block_shared + 0x180;
        for (unsigned i = 0; i < 64; i++) part[i] = 0;
        for (unsigned i = 0; i < 6; i++) part[i] = "darwin"[i];
        *(uint32_t *)(part + 0x24) = 4096;
        *(uint64_t *)(part + 0x28) = last - first + 1;
        *(uint64_t *)(part + 0x30) = 0;      /* relative to the shifted bio */
        *(uint16_t *)(part + 0x38) = 0;      /* unit 0 for the kernel */
        part[0x3a] = 0;                      /* lun */
        part[0x3b] = 0;                      /* flags */

        *(uint32_t *)((uint8_t *)block_shared + 0x10) = 1;   /* parts */
        ((efi_bio **)g(GLOBAL_BLOCK_BIOS))[0] = &g_shifted.bio;
        *(int32_t *)g(GLOBAL_WRITE_PART) = 0;
        *(int32_t *)g(GLOBAL_WRITE_REQ) = 1;
        *(uint32_t *)g(GLOBAL_WP_PLUS_ONE) = 1;
        *(uint64_t *)g(GLOBAL_WRITE_FIRST) = BLOCK_WRITE_FIRST;
        *(uint8_t *)g(GLOBAL_BLOCK_ENABLED) = 1;

        pr(msg_found, first, last, u);
        return;
    }
    pr(msg_fail);
}
