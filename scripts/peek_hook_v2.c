/* Generic read-only memory debugger staged via `oem screenshot` + `upload`.
 * Appended to the proven 79872B loader_logfix.efi; patched on the single b.eq
 * taken for "oem screenshot" (0xa1006f38 -> hook at 0xa1770000).
 */
#include <stdint.h>

#define HKOS_ENTRY_VA      0xa1770030ULL  /* converged by build_peek_loader.py */

#define LINK_STAGED_DATA   0xa1011038ULL
#define LINK_STAGED_LEN    0xa101f2e8ULL
#define LINK_FB_REPLY      0xa1007bd4ULL
#define LINK_LOG_LEN       0xa1017248ULL
#define LINK_LOG_BUF       0xa1017250ULL
#define LINK_LAST_RESULT   0xa1011040ULL

#define MAX_DUMP           (2u * 1024u * 1024u)  /* 2 MB cap: keep SizeOfImage ~9.5MB like proven v1 */

typedef void (*fb_reply_fn)(const char *, const char *);

static unsigned char outbuf[MAX_DUMP];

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

static uint64_t walk_va(uint64_t va)
{
    static const int shifts[4] = { 39, 30, 21, 12 };
    uint64_t tcr = sys_tcr();
    uint64_t ia_bits = 64 - (tcr & 0x3f);
    uint64_t mask = 0x0000fffffffff000ULL;
    uint64_t table;
    int lv, start = -1;

    if (ia_bits < 64 && (va >> ia_bits) != 0)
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

static int va_readable(uint64_t va)
{
    return walk_va(va) != 0;
}

static void copy_va_safe(unsigned char *dst, uint64_t va, uint64_t size)
{
    for (uint64_t off = 0; off < size; off += 0x1000) {
        uint64_t cur = va + off;
        if (!va_readable(cur)) {
            for (uint64_t j = 0; j < 0x1000 && off + j < size; j++)
                dst[off + j] = 0;
            continue;
        }
        uint64_t lim = 0x1000;
        if (off + lim > size)
            lim = size - off;
        const volatile uint8_t *src = (const volatile uint8_t *)(uintptr_t)cur;
        for (uint64_t j = 0; j < lim; j += 8) {
            uint64_t v = 0;
            for (int k = 0; k < 8 && (j + k) < lim; k++)
                v |= (uint64_t)src[j + k] << (8 * k);
            for (int k = 0; k < 8 && (j + k) < lim; k++)
                dst[off + j + k] = (uint8_t)(v >> (8 * k));
        }
    }
}

static uint64_t parse_hex(const char **pp)
{
    const char *p = *pp;
    while (*p == ' ')
        p++;
    if (p[0] == '0' && (p[1] == 'x' || p[1] == 'X'))
        p += 2;
    uint64_t v = 0;
    for (;;) {
        char c = *p;
        int d;
        if (c >= '0' && c <= '9')
            d = c - '0';
        else if (c >= 'a' && c <= 'f')
            d = c - 'a' + 10;
        else if (c >= 'A' && c <= 'F')
            d = c - 'A' + 10;
        else
            break;
        v = (v << 4) | (uint64_t)d;
        p++;
    }
    *pp = p;
    return v;
}

void hkos_peek_entry(const char *cmd)
{
    uint64_t pc, slide, va = 0, size = 0;
    fb_reply_fn fb;

    asm volatile("adr %0, ." : "=r"(pc));
    slide = pc - HKOS_ENTRY_VA;

    const char *argp = cmd ? cmd + 14 : "";
    while (*argp == ' ')
        argp++;
    if (*argp != '\0') {
        va = parse_hex(&argp);
        size = parse_hex(&argp);
        if (size == 0 || size > MAX_DUMP)
            size = MAX_DUMP;
        copy_va_safe(outbuf, va, size);
    } else {
        for (uint64_t i = 0; i < 0x1000; i += 8) {
            uint64_t z = 0;
            __builtin_memcpy(outbuf + i, &z, 8);
        }
        outbuf[0] = 'H'; outbuf[1] = 'K'; outbuf[2] = 'O'; outbuf[3] = 'S';
        outbuf[4] = 'V'; outbuf[5] = 'A'; outbuf[6] = '0'; outbuf[7] = '1';
        uint64_t llen = *(volatile uint32_t *)(uintptr_t)(LINK_LOG_LEN + slide);
        uint64_t sd = *(uint64_t *)(uintptr_t)(LINK_STAGED_DATA + slide);
        uint64_t sl = *(uint64_t *)(uintptr_t)(LINK_STAGED_LEN + slide);
        const uint8_t *r = (const uint8_t *)(uintptr_t)(LINK_LAST_RESULT + slide);
        for (int i = 0; i < 8; i++) {
            outbuf[0x08 + i] = (uint8_t)(slide >> (8 * i));
            outbuf[0x10 + i] = (uint8_t)(llen >> (8 * i));
            outbuf[0x18 + i] = (uint8_t)(sd >> (8 * i));
            outbuf[0x20 + i] = (uint8_t)(sl >> (8 * i));
        }
        for (int i = 0; i < 64; i++)
            outbuf[0x30 + i] = r[i];

        uint64_t lbuf_va = LINK_LOG_BUF + slide;
        uint64_t copy_l = llen < 0xff000ULL ? llen : 0xff000ULL;
        copy_va_safe(outbuf + 0x10000, lbuf_va, copy_l);

        copy_va_safe(outbuf + 0x110000, 0xa1000000ULL + slide, 0x50000ULL);
        copy_va_safe(outbuf + 0x160000, 0xa1011000ULL + slide, 0x1000ULL);
        copy_va_safe(outbuf + 0x161000, 0xa1017000ULL + slide, 0x1000ULL);
        copy_va_safe(outbuf + 0x162000, 0xa1621000ULL + slide, 0x1000ULL);
        copy_va_safe(outbuf + 0x163000, 0xa101f000ULL + slide, 0x1000ULL);
        size = 0x164000ULL;
        va = 0;
    }

    *(const char **)(uintptr_t)(LINK_STAGED_DATA + slide) = (const char *)(uintptr_t)outbuf;
    *(uint64_t *)(uintptr_t)(LINK_STAGED_LEN + slide) = size;
    fb = (fb_reply_fn)(uintptr_t)(LINK_FB_REPLY + slide);
    fb("OKAY", "");
}
