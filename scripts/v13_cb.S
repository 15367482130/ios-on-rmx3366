.text
.global _start
_start:
start_lbl:
adr x20, start_lbl
movz x12, #35456
movk x12, #1, lsl #16
sub x20, x20, x12
sub sp, sp, #0x200
str x21, [sp, #0x180]
str x22, [sp, #0x188]
str x23, [sp, #0x190]
str x30, [sp, #0x198]
movz x12, #48032
movk x12, #1, lsl #16
add x12, x20, x12
ldr x13, [x12]
cbnz x13, cb_exit
mov x13, #1
str x13, [x12]
movz x12, #47744
movk x12, #1, lsl #16
add x21, x20, x12
movz x12, #1
movk x12, #49374, lsl #16
movk x12, #47812, lsl #32
movk x12, #51729, lsl #48
str x12, [x21, #0x1a0]
movz x12, #37744
movk x12, #1, lsl #16
add x12, x20, x12
ldr x13, [x12]
str x13, [x21, #0x10]
ldr x14, [x12, #-8]
str x14, [x21, #0x18]
movz x12, #43232
movk x12, #1, lsl #16
add x12, x20, x12
ldr x23, [x12]
ldr x14, [x23, #0x28]
movz x3, #48056
movk x3, #1, lsl #16
add x3, x20, x3
mov w0, #0
mov w1, #4
mov x2, #1
str xzr, [x3]
blr x14
str x0, [sp, #0x100]
movz x12, #48056
movk x12, #1, lsl #16
add x12, x20, x12
ldr x22, [x12]
ldr x10, [sp, #0x100]
str x10, [x21, #0x190]
str x22, [x21, #0x198]
mov x0, x22
mov w1, #4096
mov w2, #1
movz x16, #15344
movk x16, #1, lsl #16
add x16, x20, x16
blr x16
movz x12, #37752
movk x12, #1, lsl #16
add x0, x20, x12
ldr x15, [x0, #8]
ldr w1, [x15]
mov x2, #1
mov x3, #4096
mov x4, x22
ldr x16, [x0, #0x18]
blr x16
str x0, [x21, #0x28]
mov x0, x22
mov w1, #4096
mov w2, #2
movz x16, #15344
movk x16, #1, lsl #16
add x16, x20, x16
blr x16
dsb sy
ldr x10, [x22]
str x10, [x21, #0x30]
ldr x10, [x22, #8]
str x10, [x21, #0x38]
ldr x10, [x22, #16]
str x10, [x21, #0x40]
ldr x10, [x22, #72]
str x10, [x21, #0x48]
movz x12, #45248
movk x12, #1, lsl #16
add x13, x20, x12
ldrb w2, [x13, #0x410]
ldrb w3, [x13, #0x44]
ldrb w4, [x13, #0x45]
ldrb w5, [x13, #0x46]
orr x6, x2, x3, lsl #8
orr x6, x6, x4, lsl #16
orr x6, x6, x5, lsl #24
str x6, [x21, #0x50]
ldr w2, [x13, #0x3dc]
ldr w3, [x13, #0x3b8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x58]
ldr w2, [x13, #0x3bc]
ldr w3, [x13, #0x3c0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x60]
ldr w2, [x13, #0x3c4]
ldr w3, [x13, #0x3c8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x68]
ldr w2, [x13, #0x3cc]
ldr w3, [x13, #0x3d0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x70]
ldr w2, [x13, #0x3d4]
uxtw x2, w2
str x2, [x21, #0x78]
movz x12, #1
movk x12, #40960, lsl #16
str x12, [x21, #0x1e0]
dmb sy
mov x0, x22
mov w1, #4096
mov w2, #1
movz x16, #15344
movk x16, #1, lsl #16
add x16, x20, x16
blr x16
ldr x13, [x21, #0x10]
mov x0, x13
mov x1, x22
mov x2, #1
mov w3, #1
movz x16, #37304
add x16, x20, x16
blr x16
sxtw x10, w0
str x10, [x21, #0xa0]
mov x0, x22
mov w1, #4096
mov w2, #2
movz x16, #15344
movk x16, #1, lsl #16
add x16, x20, x16
blr x16
dsb sy
ldr x10, [x22]
str x10, [x21, #0xa8]
ldr x10, [x22, #8]
str x10, [x21, #0xb0]
movz x12, #45248
movk x12, #1, lsl #16
add x13, x20, x12
ldrb w2, [x13, #0x410]
ldrb w3, [x13, #0x46]
orr x6, x2, x3, lsl #8
str x6, [x21, #0xb8]
ldr w2, [x13, #0x3dc]
uxtw x2, w2
str x2, [x21, #0xc0]
ldr x2, [x13, #0x3f0]
str x2, [x21, #0xe8]
ldr x2, [x13, #0x3f8]
str x2, [x21, #0xf0]
ldr w2, [x13, #0x3bc]
ldr w3, [x13, #0x3c0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0xc8]
ldr w2, [x13, #0x3c4]
ldr w3, [x13, #0x3c8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0xd0]
ldr w2, [x13, #0x3cc]
ldr w3, [x13, #0x3d0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0xd8]
ldr w2, [x13, #0x3d4]
uxtw x2, w2
str x2, [x21, #0xe0]
movz x12, #45256
movk x12, #1, lsl #16
add x12, x20, x12
ldr x13, [x12]
str x13, [x21, #0x110]
add x14, x13, #0x4000
ldr w2, [x14, #0x20]
ldr w3, [x14, #0x24]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x118]
ldr w2, [x14, #0x30]
ldr w3, [x14, #0x60]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x120]
ldr w2, [x14, #0x50]
ldr w3, [x14, #0x54]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x128]
ldr w2, [x14, #0x58]
ldr w3, [x14, #0x5c]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x130]
ldr x2, [x14, #0x50]
uxtw x2, w2
ldr x10, [x2]
str x10, [x21, #0x138]
ldr x10, [x2, #8]
str x10, [x21, #0x140]
ldr x10, [x2, #16]
str x10, [x21, #0x148]
ldr x10, [x2, #32]
str x10, [x21, #0x150]
movz x12, #43232
movk x12, #1, lsl #16
add x12, x20, x12
ldr x13, [x12]
ldr x14, [x13, #0x138]
str x14, [sp, #0x108]
mov w0, #2
movz x12, #37288
movk x12, #1, lsl #16
add x1, x20, x12
mov x2, xzr
add x3, sp, #0x110
add x4, sp, #0x118
str xzr, [sp, #0x110]
str xzr, [sp, #0x118]
ldr x14, [sp, #0x108]
blr x14
str x0, [x21, #0x170]
ldr x10, [sp, #0x110]
str x10, [x21, #0x178]
mov w0, #2
movz x12, #48000
movk x12, #1, lsl #16
add x1, x20, x12
mov x2, xzr
add x3, sp, #0x120
add x4, sp, #0x128
str xzr, [sp, #0x120]
str xzr, [sp, #0x128]
ldr x14, [sp, #0x108]
blr x14
str x0, [x21, #0x180]
ldr x10, [sp, #0x120]
str x10, [x21, #0x188]
movz x12, #2
movk x12, #53470, lsl #16
str x12, [x21, #0x1e8]
movz x12, #20037
movk x12, #24388, lsl #16
movk x12, #17732, lsl #32
movk x12, #17990, lsl #48
str x12, [x21, #0x1f8]
dmb sy
movz x12, #17457
movk x12, #21334, lsl #16
movk x12, #21830, lsl #32
movk x12, #18507, lsl #48
str x12, [x21, #0]
dmb sy
cb_exit:
ldr x21, [sp, #0x180]
ldr x22, [sp, #0x188]
ldr x23, [sp, #0x190]
ldr x30, [sp, #0x198]
add sp, sp, #0x200
ret
