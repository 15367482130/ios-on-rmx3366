p = 'hkos_part_dxe.c'
s = open(p).read()
dbg = r'''
/* debug marker straight into xnuloader static log ring (loader_logfix.efi layout) */
static void dbg(const char *s)
{
    volatile uint8_t *buf = (volatile uint8_t *)0xa1017250ULL;
    volatile uint32_t *len = (volatile uint32_t *)0xa1017248ULL;
    for (; *s; s++) {
        uint32_t n = *len;
        if (n < 0x7ffe) { buf[n] = (uint8_t)*s; *len = n + 1; }
    }
}
static void dbg_hex(const char *tag, uint64_t v)
{
    static const char hx[] = "0123456789abcdef";
    dbg(tag);
    for (int i = 60; i >= 0; i -= 4) dbg(&hx[(v >> i) & 15]);
    dbg("\n");
}

'''
s = s.replace('struct gpt_header {', dbg + 'struct gpt_header {', 1)
s = s.replace('    rc = bs->allocate_pool(EfiLoaderData, 65536, (void **)&sector);',
              '    dbg("HKOSPartDxe: start\n");\n    rc = bs->allocate_pool(EfiLoaderData, 65536, (void **)&sector);', 1)
s = s.replace('    if (EFI_ERROR(rc)) return rc;\n\n    for (uint64_t i = 0; i < count; i++) {',
              '    dbg_hex("HKOSPartDxe: locate rc=", rc);\n    dbg_hex("HKOSPartDxe: count=", count);\n    if (EFI_ERROR(rc)) return rc;\n\n    for (uint64_t i = 0; i < count; i++) {', 1)
s = s.replace('        if (bio->media == NULL || bio->media->logical || bio->media->block_size != 4096) continue;',
              '        dbg_hex("HKOSPartDxe: bio bs=", bio->media ? bio->media->block_size : 0);\n        dbg_hex("HKOSPartDxe: bio logical=", bio->media ? bio->media->logical : 99);\n        if (bio->media == NULL || bio->media->logical || bio->media->block_size != 4096) continue;', 1)
s = s.replace('        if (g->signature[0] !=', '        dbg("HKOSPartDxe: GPT sig\n");\n        if (g->signature[0] !=', 1)
s = s.replace('            if (!nmatch || pe->name[6] != 0) continue;',
              '            if (nmatch && pe->name[6] == 0) dbg_hex("HKOSPartDxe: darwin lba=", pe->first_lba);\n            if (!nmatch || pe->name[6] != 0) continue;', 1)
s = s.replace('            return install(&child,',
              '            dbg("HKOSPartDxe: installing\n");\n            rc = install(&child,', 1)
s = s.replace('                (void *)0);\n        }',
              '                (void *)0);\n            dbg_hex("HKOSPartDxe: install rc=", rc);\n            return rc;\n        }', 1)
s = s.replace('    return 0;   /* EFI_SUCCESS: no matching GPT partition yet */',
              '    dbg("HKOSPartDxe: no match\n");\n    return 0;', 1)
open(p, 'w').write(s)
print('debug markers added')
