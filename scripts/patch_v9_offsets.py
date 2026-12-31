p = 'work/build_v9_clean.py'
s = open(p, encoding='utf-8').read()
old1 = ("'sub sp, sp, #0x400',\n      'stp x19, x20, [sp, #0x300]', 'stp x21, x22, [sp, #0x310]', 'stp x23, x24, [sp, #0x320]',\n"
        "      'stp x25, x26, [sp, #0x330]', 'stp x27, x28, [sp, #0x340]', 'str x30, [sp, #0x350]'")
new1 = ("'sub sp, sp, #0x2c0',\n      'stp x19, x20, [sp, #0x1c0]', 'stp x21, x22, [sp, #0x1d0]', 'stp x23, x24, [sp, #0x1e0]',\n"
        "      'stp x25, x26, [sp, #0x1f0]', 'str x27, [sp, #0x200]', 'str x28, [sp, #0x208]', 'str x30, [sp, #0x210]'")
assert old1 in s
s = s.replace(old1, new1)

old2 = ("'ldp x19, x20, [sp, #0x300]', 'ldp x21, x22, [sp, #0x310]', 'ldp x23, x24, [sp, #0x320]',\n"
        "    'ldp x25, x26, [sp, #0x330]', 'ldp x27, x28, [sp, #0x340]', 'ldr x30, [sp, #0x350]',\n    'add sp, sp, #0x400',")
new2 = ("'ldp x19, x20, [sp, #0x1c0]', 'ldp x21, x22, [sp, #0x1d0]', 'ldp x23, x24, [sp, #0x1e0]',\n"
        "    'ldp x25, x26, [sp, #0x1f0]', 'ldr x27, [sp, #0x200]', 'ldr x28, [sp, #0x208]', 'ldr x30, [sp, #0x210]',\n    'add sp, sp, #0x2c0',")
assert old2 in s
s = s.replace(old2, new2)

reps = [
    ('add x3, sp, #0x200', 'add x3, sp, #0x100'),
    ('add x4, sp, #0x208', 'add x4, sp, #0x108'),
    ('str xzr, [sp, #0x200]', 'str xzr, [sp, #0x100]'),
    ('str xzr, [sp, #0x208]', 'str xzr, [sp, #0x108]'),
    ('ldr x25, [sp, #0x208]', 'ldr x25, [sp, #0x108]'),
    ('ldr x26, [sp, #0x200]', 'ldr x26, [sp, #0x100]'),
    ('add x2, sp, #0x280', 'add x2, sp, #0x160'),
    ('str xzr, [sp, #0x280]', 'str xzr, [sp, #0x160]'),
    ('ldr x14, [sp, #0x280]', 'ldr x14, [sp, #0x160]'),
    ('add x3, sp, #0x230', 'add x3, sp, #0x110'),
    ('add x4, sp, #0x238', 'add x4, sp, #0x118'),
    ('str xzr, [sp, #0x230]', 'str xzr, [sp, #0x110]'),
    ('str xzr, [sp, #0x238]', 'str xzr, [sp, #0x118]'),
    ('ldr x10, [sp, #0x230]', 'ldr x10, [sp, #0x110]'),
]
for a, b in reps:
    assert a in s, a
    s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('offsets patched OK')
