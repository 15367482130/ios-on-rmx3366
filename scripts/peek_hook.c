/* Read-only post-mortem RAM snapshot staged via `oem screenshot` + `upload`.
 * Appended to the proven-booting 79872B loader_logfix.efi as section .hkosc at
 * link VA 0xa1770000 (loader base 0xa1000000 + section RVA 0x770000).
 *
 * Hook site: the b.eq taken on exact match of "oem screenshot" (at 0xa1006f38).
 * Replaced by unconditional `b hkos_peek_entry`, so it only runs for that one
 * command and receives x0 = cmd just like the original handler did.
 */
#include <stdint.h>

#define HKOS_ENTRY_VA      0xa1770024ULL  /* converged by build_peek_loader.py */

/* Link-time VAs inside loader_logfix.efi (all shifted by loader runtime slide) */
#define LINK_STAGED_DATA   0xa1011038ULL
#define LINK_STAGED_LEN    0xa101f2e8ULL
#define LINK_FB_REPLY      0xa1007bd4ULL

#define PANIC_PA           0xa3f00000ULL
#define PANIC_SIZE         0x80000ULL
#define PRAM_OFF           0x1000ULL
#define LOGWIN_OFF         0x81000ULL
#define LOGWIN_SIZE        0x200000ULL
#define SNAP1_SIZE         (LOGWIN_OFF + LOGWIN_SIZE)  /* 0x281000 */
#define LBUF_OFF           SNAP1_SIZE
#define LBUF_MAX           0x40000ULL
#define TOTAL_SIZE         (SNAP1_SIZE + LBUF_MAX)  /* add loader's own log_buf */

#define LINK_LOG_LEN       0xa1017248ULL
#define LINK_LOG_BUF       0xa1017250ULL
#define LINK_LAST_RESULT   0xa1011040ULL
#define LINK_STAGED_LEN_V  0xa101f2e8ULL

#define SCAN_LO            0x200000000ULL
#define SCAN_HI            0x206000000ULL

typedef void (*fb_reply_fn)(const char *, const char *);

/* Lives in virtual-only .bss tail of our merged section (VirtualSize >> raw size).
 * Runtime address is materialized by PC-relative adrp+add from clang, so it is
 * valid regardless of where UEFI loaded the loader image. */
static unsigned char outbuf[TOTAL_SIZE];

static inline uint64_t sys_ttbr0(void)
{
    uint64_t v;
    asm volatile("mrs %0, ttbr0_el1" : "=r"(v));
    return v;
}

static inline uint64_t sys_tcr(void)
{
    uint64_t v;
    asm volatile("mrs %0, tcr_el1" : "=r"(v));
    return v;
}

/* Walk UEFI's TTBR0 page tables for a VA, returning its PA or 0 if unmapped. */
static uint64_t walk_va(uint64_t va)
{
    static const int shifts[4] = { 39, 30, 21, 12 };
    uint64_t tcr = sys_tcr();
    uint64_t t0sz = tcr & 0x3f;
    uint64_t ia_bits = 64 - t0sz;
    uint64_t mask = 0x0000fffffffff000ULL;
    uint64_t table;
    int lv, start = -1;

    if ((va >> ia_bits) != 0 && ia_bits < 64)
        return 0;
    for (lv = 0; lv < 4; lv++) {
        if ((uint64_t)shifts[lv] < ia_bits) {
            start = lv;
            break;
        }
    }
    if (start < 0)
        return 0;
    table = sys_ttbr0() & mask;

    for (lv = start; lv < 4; lv++) {
        int shift = shifts[lv];
        uint64_t idx = (va >> shift) & 0x1ffULL;
        uint64_t desc;
        uint64_t span = 1ULL << shift;

        if (table < 0x80000000ULL || table > 0x10000000000ULL)
            return 0;
        desc = *(volatile uint64_t *)(uintptr_t)(table + idx * 8);
        if ((desc & 1) == 0)
            return 0;
        if (lv < 3 && (desc & 3) == 3) {
            table = desc & mask;
            continue;
        }
        if ((desc & 3) == 1 || lv == 3) {
            uint64_t base = (desc & mask) & ~(span - 1);
            return base + (va & (span - 1));
        }
        return 0;
    }
    return 0;
}

static int phys_mapped_4k(uint64_t pa)
{
    uint64_t got = walk_va(pa);
    return got == pa;
}

static uint64_t read_phys64(uint64_t pa)
{
    return *(volatile const uint64_t *)(uintptr_t)pa;
}

static void copy_phys(void *dst, uint64_t pa, uint64_t size)
{
    uint8_t *d = (uint8_t *)dst;
    for (uint64_t off = 0; off < size; off += 0x1000) {
        uint64_t cur = pa + off;
        if (!phys_mapped_4k(cur)) {
            for (uint64_t j = 0; j < 0x1000 && off + j < size; j++)
                d[off + j] = 0;
            continue;
        }
        for (uint64_t j = 0; j < 0x1000 && off + j < size; j += 8) {
            uint64_t v = read_phys64(cur + j);
            for (int k = 0; k < 8; k++)
                d[off + j + k] = (uint8_t)(v >> (8 * k));
        }
    }
}

static void put_u64(uint64_t off, uint64_t v)
{
    for (int i = 0; i < 8; i++)
        outbuf[off + i] = (uint8_t)(v >> (8 * i));
}

void hkos_peek_entry(const char *cmd)
{
    uint64_t pc;
    static const uint8_t magic[8] = { 'H', 'K', 'O', 'S', 'P', 'K', '0', '1' };
    static const char needle[] = "ufs: native direct: entering self-offer path";
    const int nlen = 44;
    uint64_t slide, base, hit_pa = 0, win_start = 0, needle_off = 0, pram_magic = 0, pages_scanned = 0;
    fb_reply_fn fb;

    (void)cmd;
    asm volatile("adr %0, ." : "=r"(pc));
    slide = pc - HKOS_ENTRY_VA;

    for (uint64_t i = 0; i < 0x1000; i += 8) {
        uint64_t z = 0;
        __builtin_memcpy(outbuf + i, &z, 8);
    }
    for (int i = 0; i < 8; i++)
        outbuf[i] = magic[i];

    /* Region 0: XNU pram panic region (0xa3f00000, 512 KB). */
    if (phys_mapped_4k(PANIC_PA)) {
        pram_magic = read_phys64(PANIC_PA);
        copy_phys(outbuf + PRAM_OFF, PANIC_PA, PANIC_SIZE);
    }

    /* Exact pointer mailbox written by our kernel at physical 0xa3f7f000. */
    uint64_t mb_pa = 0xa3f7f000ULL;
    if (phys_mapped_4k(mb_pa)) {
        uint64_t m0 = read_phys64(mb_pa);
        uint64_t log_pa = read_phys64(mb_pa + 8);
        uint64_t len_pa = read_phys64(mb_pa + 16);
        put_u64(0x58, m0);
        put_u64(0x60, log_pa);
        put_u64(0x68, len_pa);
        put_u64(0x70, read_phys64(mb_pa + 32));   /* list PA */
        put_u64(0x78, read_phys64(mb_pa + 40));   /* IE */
        if (m0 == 0x3130525450534b48ULL && log_pa != 0 && phys_mapped_4k(log_pa) && phys_mapped_4k(log_pa + 0x180000 - 0x1000)) {
            uint64_t lv = read_phys64(len_pa & ~7ULL);
            uint64_t llen = (len_pa & 4) ? (lv >> 32) : (lv & 0xffffffffULL);
            win_start = log_pa;
            hit_pa = log_pa;
            needle_off = llen;  /* store loader_log_len here when using exact pointer */
            copy_phys(outbuf + LOGWIN_OFF, log_pa, LOGWIN_SIZE);
            put_u64(0x08, hit_pa);
            put_u64(0x10, needle_off);
            put_u64(0x38, win_start);
        }
    }
    if (hit_pa != 0) {
        /* Already staged exact window via mailbox; finish header and reply. */
        goto finish_snapshot;
    }

    /* Scan DRAM around kernel load address for our known early hk_say string. */
    uint64_t exp0 = 0, exp1 = 0;
    for (int k = 0; k < 8; k++) {
        exp0 |= (uint64_t)(uint8_t)needle[k] << (8 * k);
        exp1 |= (uint64_t)(uint8_t)needle[8 + k] << (8 * k);
    }
    for (uint64_t page = SCAN_LO; page < SCAN_HI && hit_pa == 0; page += 0x1000) {
        if (!phys_mapped_4k(page))
            continue;
        pages_scanned++;
        /* Byte-by-byte scan: loader_log packs characters at arbitrary byte offsets. */
        for (uint64_t off = 0; off < 0x1000; off++) {
            uint64_t pa = page + off;
            if (*(volatile const uint8_t *)(uintptr_t)pa != (uint8_t)'u')
                continue;
            /* check first 16 bytes */
            int ok = 1;
            for (int k = 1; k < 16; k++) {
                if (*(volatile const uint8_t *)(uintptr_t)(pa + k) != (uint8_t)needle[k]) {
                    ok = 0;
                    break;
                }
            }
            if (!ok)
                continue;
            for (int k = 16; k < nlen; k++) {
                if (*(volatile const uint8_t *)(uintptr_t)(pa + k) != (uint8_t)needle[k]) {
                    ok = 0;
                    break;
                }
            }
            if (ok) {
                hit_pa = pa;
                break;
            }
        }
    }

    if (hit_pa != 0) {
        win_start = (hit_pa & ~0x3fffULL) - 0x40000ULL;
        needle_off = hit_pa - win_start;
        copy_phys(outbuf + LOGWIN_OFF, win_start, LOGWIN_SIZE);
    }

    put_u64(0x08, hit_pa);
    put_u64(0x10, needle_off);
    put_u64(0x18, pram_magic);
    put_u64(0x20, sys_tcr());
    put_u64(0x28, sys_ttbr0());
    put_u64(0x30, pages_scanned);
    put_u64(0x38, win_start);
    put_u64(0x40, TOTAL_SIZE);
    /* keep slide value recorded too so we can sanity-check relocation math */
    put_u64(0x48, slide);
    base = (uint64_t)(uintptr_t)&outbuf[0];
    put_u64(0x50, base);

finish_snapshot:
    {
        /* Loader's own globals via VA + slide (loader's own mapping). */
        uint32_t llen = *(volatile uint32_t *)(uintptr_t)(LINK_LOG_LEN + slide);
        const uint8_t *lbuf = (const uint8_t *)(uintptr_t)(LINK_LOG_BUF + slide);
        const char *lr = (const char *)(uintptr_t)(LINK_LAST_RESULT + slide);
        uint64_t copy_n = llen < LBUF_MAX ? (uint64_t)llen : LBUF_MAX;

        put_u64(0x88, llen);
        put_u64(0x90, (uint64_t)(uintptr_t)lbuf);
        for (int i = 0; i < 64; i++)
            outbuf[0xb0 + i] = (uint8_t)lr[i];
        for (uint64_t i = 0; i < LBUF_MAX; i++)
            outbuf[LBUF_OFF + i] = (i < copy_n) ? lbuf[i] : 0;
        put_u64(0xd8, llen);
    }
    outbuf[0xf0] = 'E';
    outbuf[0xf1] = 'N';
    outbuf[0xf2] = 'D';
    put_u64(0x40, TOTAL_SIZE);
    put_u64(0x48, slide);
    put_u64(0x50, (uint64_t)(uintptr_t)&outbuf[0]);

    *(const char **)(uintptr_t)(LINK_STAGED_DATA + slide) = (const char *)(uintptr_t)outbuf;
    *(uint64_t *)(uintptr_t)(LINK_STAGED_LEN + slide) = TOTAL_SIZE;
    fb = (fb_reply_fn)(uintptr_t)(LINK_FB_REPLY + slide);
    fb("OKAY", "");
}
