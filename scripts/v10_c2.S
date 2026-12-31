.text
.global _start
_start:
start_lbl:
sub sp, sp, #0x2c0
stp x19, x20, [sp, #0x1c0]
stp x21, x22, [sp, #0x1d0]
stp x23, x24, [sp, #0x1e0]
stp x25, x26, [sp, #0x1f0]
str x27, [sp, #0x200]
str x28, [sp, #0x208]
str x30, [sp, #0x210]
adr x20, start_lbl
movz x12, #35328
movk x12, #1, lsl #16
sub x20, x20, x12
movz x12, #47744
movk x12, #1, lsl #16
add x21, x20, x12
str x20, [x21, #0x08]
movz x12, #40240
movk x12, #1, lsl #16
add x12, x20, x12
ldr x22, [x12]
str x22, [x21, #0x10]
cbz x22, skip_a_calls
mov x0, x22
movz x16, #43304
add x16, x20, x16
blr x16
uxtw x10, w0
str x10, [x21, #0x20]
mov x0, x22
movz x16, #41768
add x16, x20, x16
blr x16
uxtw x10, w0
str x10, [x21, #0x28]
b after_a_calls
skip_a_calls:
str xzr, [x21, #0x20]
str xzr, [x21, #0x28]
after_a_calls:
movz x12, #45248
movk x12, #1, lsl #16
add x13, x20, x12
ldrb w2, [x13, #0x9a]
ldrb w3, [x13, #0x89]
ldrb w4, [x13, #0x88]
ldrb w5, [x13, #0x94]
orr x6, x2, x3, lsl #8
orr x6, x6, x4, lsl #16
orr x6, x6, x5, lsl #24
str x6, [x21, #0x30]
add x6, x13, #0xc8
mov x7, xzr
mov x8, xzr
lu_loop:
ldrb w9, [x6]
lsl x9, x9, x8
orr x7, x7, x9
add x8, x8, #8
add x6, x6, #0x14
cmp x8, #64
b.ne lu_loop
str x7, [x21, #0x38]
ldr w2, [x13, #0x3dc]
ldr w3, [x13, #0x3b8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0xf8]
ldr w2, [x13, #0x3bc]
ldr w3, [x13, #0x3c0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x100]
ldr w2, [x13, #0x3c4]
ldr w3, [x13, #0x3c8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x108]
ldr w2, [x13, #0x3cc]
ldr w3, [x13, #0x3d0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x110]
ldr w2, [x13, #0x3d4]
uxtw x2, w2
str x2, [x21, #0x118]
movz x12, #37744
movk x12, #1, lsl #16
add x13, x20, x12
ldr x14, [x13]
str x14, [x21, #0x40]
ldr x14, [x13, #-8]
str x14, [x21, #0x48]
movz x12, #272
add x14, x13, x12
ldr x14, [x14]
str x14, [x21, #0x50]
movz x12, #40512
movk x12, #1, lsl #16
add x12, x20, x12
ldr x14, [x12]
str x14, [x21, #0x58]
movz x12, #37744
movk x12, #1, lsl #16
add x13, x20, x12
mov x7, xzr
mov x8, xzr
cr_loop:
ldr x9, [x13]
cmp x9, #0
cset x9, ne
lsl x9, x9, x8
orr x7, x7, x9
add x8, x8, #1
movz x12, #272
add x13, x13, x12
cmp x8, #8
b.ne cr_loop
str x7, [x21, #0x68]
ldr x22, [x21, #0x10]
cbz x22, skip_9058
mov x0, x22
add x1, sp, #0x20
movz x16, #36952
add x16, x20, x16
blr x16
sxtw x10, w0
str x10, [x21, #0x18]
ldrb w2, [sp, #0x22]
ldr w3, [sp, #0x74]
ldr w4, [sp, #0x4c]
uxtw x3, w3
uxtw x4, w4
orr x6, x2, x3, lsl #8
orr x6, x6, x4, lsl #40
str x6, [x21, #0x60]
b after_9058
skip_9058:
str xzr, [x21, #0x18]
after_9058:
movz x12, #43232
movk x12, #1, lsl #16
add x12, x20, x12
ldr x23, [x12]
movz x12, #312
ldr x24, [x23, x12]
str x24, [sp, #0x168]
mov w0, #2
movz x12, #37288
movk x12, #1, lsl #16
add x1, x20, x12
mov x2, xzr
add x3, sp, #0x100
add x4, sp, #0x108
str xzr, [sp, #0x100]
str xzr, [sp, #0x108]
blr x24
str x0, [x21, #0x70]
ldr x10, [sp, #0x100]
str x10, [x21, #0x78]
movz x12, #264
ldr x22, [x23, x12]
str x22, [sp, #0x170]
ldr x25, [sp, #0x108]
ldr x26, [sp, #0x100]
str xzr, [sp, #0x178]
str xzr, [sp, #0x180]
str xzr, [sp, #0x188]
cmp x25, #0
b.eq cc_loop_done
mov x24, xzr
cc_loop:
cmp x24, x26
b.hs cc_loop_done
cmp x24, #64
b.hs cc_loop_done
ldr x0, [x25, x24, lsl #3]
mov x1, xzr
mov x2, xzr
mov w3, #1
blr x22
ldr x10, [sp, #0x178]
orr x10, x10, x0
str x10, [sp, #0x178]
cmp x0, #0
beq cc_ok
ldr x10, [sp, #0x180]
add x10, x10, #1
str x10, [sp, #0x180]
cc_ok:
ldr x10, [sp, #0x188]
add x10, x10, #1
str x10, [sp, #0x188]
add x24, x24, #1
b cc_loop
cc_loop_done:
ldr x10, [sp, #0x180]
ldr x11, [sp, #0x188]
lsl x11, x11, #32
orr x10, x10, x11
str x10, [x21, #0x88]
mov x0, xzr
mov x1, xzr
mov x2, xzr
mov w3, #1
blr x22
str x0, [x21, #0x90]
ldr x24, [sp, #0x168]
mov w0, #2
movz x12, #37288
movk x12, #1, lsl #16
add x1, x20, x12
mov x2, xzr
add x3, sp, #0x110
add x4, sp, #0x118
str xzr, [sp, #0x110]
str xzr, [sp, #0x118]
blr x24
str x0, [x21, #0x98]
ldr x10, [sp, #0x110]
str x10, [x21, #0xa0]
ldr x10, [sp, #0x178]
str x10, [x21, #0x80]
ldr x25, [sp, #0x118]
ldr x26, [sp, #0x110]
ldr x22, [x23, #0x98]
movz x12, #37288
movk x12, #1, lsl #16
add x27, x20, x12
str xzr, [sp, #0x190]
str xzr, [sp, #0x198]
str xzr, [sp, #0x1a0]
str xzr, [sp, #0x1a8]
str xzr, [sp, #0x1b0]
cmp x25, #0
b.eq bio2_done
mov x24, xzr
bio2_loop:
cmp x24, x26
b.hs bio2_done
cmp x24, #64
b.hs bio2_done
ldr x0, [x25, x24, lsl #3]
mov x1, x27
add x2, sp, #0x160
str xzr, [sp, #0x160]
blr x22
cbnz x0, bio2_next
ldr x14, [sp, #0x160]
cbz x14, bio2_next
ldr x15, [x14, #8]
cbz x15, bio2_next
ldr x10, [sp, #0x190]
add x10, x10, #1
str x10, [sp, #0x190]
ldrb w3, [x15, #5]
ldrb w4, [x15, #6]
cbz w3, bio2_next
cbnz w4, bio2_next
ldr x10, [sp, #0x198]
add x10, x10, #1
str x10, [sp, #0x198]
cmp x10, #1
b.ne bio2_next
ldr w3, [x15, #0xc]
uxtw x3, w3
str x3, [sp, #0x1b0]
ldr x4, [x15, #0x18]
str x4, [sp, #0x1a0]
ldrb w3, [x15, #4]
ldrb w5, [x15, #7]
orr x5, x3, x5, lsl #8
str x5, [sp, #0x1a8]
bio2_next:
add x24, x24, #1
b bio2_loop
bio2_done:
ldr x10, [sp, #0x190]
ldr x11, [sp, #0x198]
lsl x11, x11, #32
orr x10, x10, x11
str x10, [x21, #0xa8]
ldr x10, [sp, #0x1b0]
str x10, [x21, #0xb0]
ldr x10, [sp, #0x1a0]
str x10, [x21, #0xb8]
ldr x10, [sp, #0x1a8]
str x10, [x21, #0xc0]
ldr x24, [sp, #0x168]
mov w0, #2
movz x12, #48128
movk x12, #1, lsl #16
add x1, x20, x12
mov x2, xzr
add x3, sp, #0x120
add x4, sp, #0x128
str xzr, [sp, #0x120]
str xzr, [sp, #0x128]
blr x24
str x0, [x21, #0xc8]
ldr x10, [sp, #0x120]
str x10, [x21, #0xd0]
ldr x25, [sp, #0x128]
ldr x26, [sp, #0x120]
ldr x22, [x23, #0x98]
movz x12, #48128
movk x12, #1, lsl #16
add x27, x20, x12
mov x19, xzr
mov x28, xzr
str xzr, [sp, #0x1d0]
str xzr, [sp, #0x1d8]
str xzr, [sp, #0x1e0]
cmp x25, #0
b.eq pi_done
mov x24, xzr
pi_loop:
cmp x24, x26
b.hs pi_done
cmp x24, #64
b.hs pi_done
ldr x0, [x25, x24, lsl #3]
mov x1, x27
add x2, sp, #0x160
str xzr, [sp, #0x160]
blr x22
cbnz x0, pi_next
ldr x14, [sp, #0x160]
cbz x14, pi_next
ldr w3, [x14, #4]
cmp w3, #2
b.ne pi_next
add x19, x19, #1
ldr x4, [x14, #0x30]
ldr x5, [x14, #0x48]
movz x6, #12288
movk x6, #387, lsl #16
cmp x4, x6
b.ne pi_next
movz x6, #100
movk x6, #97, lsl #16
movk x6, #114, lsl #32
movk x6, #119, lsl #48
cmp x5, x6
b.ne pi_next
mov x28, xzr
mov x28, #1
str x4, [sp, #0x1d0]
ldr x4, [x14, #0x38]
str x4, [sp, #0x1d8]
ldr x4, [x14, #0x20]
str x4, [sp, #0x1e0]
pi_next:
add x24, x24, #1
b pi_loop
pi_done:
and x19, x19, #0xffffffff
lsl x28, x28, #32
orr x19, x19, x28
str x19, [x21, #0xd8]
ldr x10, [sp, #0x1d0]
str x10, [x21, #0xe0]
ldr x10, [sp, #0x1d8]
str x10, [x21, #0xe8]
ldr x10, [sp, #0x1e0]
str x10, [x21, #0xf0]
movz x12, #17457
movk x12, #21334, lsl #16
movk x12, #21830, lsl #32
movk x12, #18507, lsl #48
str x12, [x21, #0]
movz x12, #20037
movk x12, #24388, lsl #16
movk x12, #17732, lsl #32
movk x12, #17990, lsl #48
str x12, [x21, #0x158]
movz x12, #11452
add x12, x20, x12
ldp x19, x20, [sp, #0x1c0]
ldp x21, x22, [sp, #0x1d0]
ldp x23, x24, [sp, #0x1e0]
ldp x25, x26, [sp, #0x1f0]
ldr x27, [sp, #0x200]
ldr x28, [sp, #0x208]
ldr x30, [sp, #0x210]
add sp, sp, #0x2c0
mov x0, xzr
br x12
