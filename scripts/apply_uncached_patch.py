p = 'work/upstream/xnu/files/bsd/dev/hk_ufshc.c'
s = open(p, encoding='utf-8').read()

anchor = 'extern void FlushPoC_DcacheRegion(vm_offset_t va, size_t length);'
assert anchor in s
helper = (
    anchor + '\n'
    'static bool hc_area_uncached;\n'
    'static void hc_desc_flush(vm_offset_t va, size_t len)\n'
    '{\n'
    '\tif (!hc_area_uncached)\n'
    '\t\tFlushPoC_DcacheRegion(va, len);\n'
    '\telse\n'
    '\t\t__asm__ volatile("dsb sy" ::: "memory");\n'
    '}\n'
    'void ufshc_set_uncached_area(bool on) { hc_area_uncached = on; }\n'
)
s = s.replace(anchor, helper, 1)

pairs = [
    ('FlushPoC_DcacheRegion((vm_offset_t)s->ucd, 2048);', 'hc_desc_flush((vm_offset_t)s->ucd, 2048);', 3),
    ('FlushPoC_DcacheRegion((vm_offset_t)s->utrd, 32);', 'hc_desc_flush((vm_offset_t)s->utrd, 32);', 3),
    ('FlushPoC_DcacheRegion((vm_offset_t)s0->utrd, 32);', 'hc_desc_flush((vm_offset_t)s0->utrd, 32);', 1),
    ('FlushPoC_DcacheRegion((vm_offset_t)s0->ucd, 2048);', 'hc_desc_flush((vm_offset_t)s0->ucd, 2048);', 1),
    ('FlushPoC_DcacheRegion((vm_offset_t)hc_mb_ptr, 128);', 'hc_desc_flush((vm_offset_t)hc_mb_ptr, 128);', 1),
]
for a, b, cnt in pairs:
    assert s.count(a) == cnt, (a, s.count(a))
    s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)

h = 'work/upstream/xnu/files/bsd/dev/hk_ufshc.h'
sh = open(h, encoding='utf-8').read()
assert 'void ufshc_set_self_mode(bool on);' in sh
sh = sh.replace('void ufshc_set_self_mode(bool on);', 'void ufshc_set_self_mode(bool on);\nvoid ufshc_set_uncached_area(bool on);', 1)
open(h, 'w', encoding='utf-8').write(sh)

u = 'work/upstream/xnu/files/bsd/dev/hk_ufs.c'
su = open(u, encoding='utf-8').read()
old = 'area = (uint8_t *)ml_io_map(0xa3f20000ULL, 0x12000);'
assert su.count(old) == 1
su = su.replace(old, old + '\n\t\t\tufshc_set_uncached_area(area != NULL);', 1)
open(u, 'w', encoding='utf-8').write(su)
print('all C edits applied cleanly')
