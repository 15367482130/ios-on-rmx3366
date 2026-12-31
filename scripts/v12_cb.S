.text
.global _start
_start:
start_lbl:
adr x20, start_lbl
movz x12, #54784
movk x12, #1, lsl #16
sub x20, x20, x12
sub sp, sp, #0x400
str x19, [sp, #0x280]
str x21, [sp, #0x288]
str x22, [sp, #0x290]
str x23, [sp, #0x298]
str x24, [sp, #0x2a0]
str x25, [sp, #0x2a8]
str x26, [sp, #0x2b0]
str x27, [sp, #0x2b8]
str x28, [sp, #0x2c0]
str x30, [sp, #0x2d0]
movz x12, #59936
movk x12, #1, lsl #16
add x12, x20, x12
ldr x13, [x12]
cbnz x13, cb_exit
mov x13, #1
str x13, [x12]
dmb sy
movz x12, #59392
movk x12, #1, lsl #16
add x21, x20, x12
movz x12, #47812, lsl #32
movk x12, #51729, lsl #48
str x12, [x21, #0x1a0]
movz x12, #37744
movk x12, #1, lsl #16
add x12, x20, x12
ldr x13, [x12]
str x13, [x21, #0x10]
ldr x14, [x12, #-8]
str x14, [x21, #0x18]
movz x12, #37752
movk x12, #1, lsl #16
add x12, x20, x12
str x12, [x21, #0x20]
movz x12, #2, lsl #16
add x22, x20, x12
movz x10, #43690
movk x10, #43690, lsl #16
movk x10, #43690, lsl #32
movk x10, #43690, lsl #48
str x10, [x22]
str x10, [x22, #8]
mov x9, xzr
.LccA_loop:
add x10, x22, x9
dc cvac, x10
add x9, x9, #64
cmp x9, #4096
b.ne .LccA_loop
dsb sy
dmb sy
ldr x14, [x21, #0x20]
ldr x15, [x14, #8]
ldr w1, [x15]
mov x2, #1
mov x3, #4096
mov x4, x22
mov x0, x14
ldr x16, [x14, #0x18]
blr x16
str x0, [x21, #0x28]
mov x9, xzr
.LivA_loop:
add x10, x22, x9
dc ivac, x10
add x9, x9, #64
cmp x9, #4096
b.ne .LivA_loop
dsb sy
dmb sy
ldr x10, [x22]
str x10, [x21, #0x30]
ldr x10, [x22, #8]
str x10, [x21, #0x38]
ldr w2, [x22, #12]
ldr w3, [x22, #16]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x40]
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
ldrb w7, [x13, #0x48]
uxtw x7, w7
orr x6, x6, x7, lsl #32
str x6, [x21, #80]
ldr w2, [x13, #0x3dc]
ldr w3, [x13, #0x3b8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #88]
ldr w2, [x13, #0x3bc]
ldr w3, [x13, #0x3c0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #96]
ldr w2, [x13, #0x3c4]
ldr w3, [x13, #0x3c8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #104]
ldr w2, [x13, #0x3cc]
ldr w3, [x13, #0x3d0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #112]
ldr w2, [x13, #0x3d4]
uxtw x2, w2
str x2, [x21, #120]
movz x12, #45248
movk x12, #1, lsl #16
add x13, x20, x12
ldr w2, [x13, #0x39c]
ldr w3, [x13, #0x3a0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x80]
ldr w2, [x13, #0x3a4]
ldr w3, [x13, #0x3a8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x88]
ldr w2, [x13, #0x3ac]
ldr w3, [x13, #0x3b0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #0x90]
ldr w2, [x13, #0x3b4]
uxtw x2, w2
str x2, [x21, #0x98]
movz x10, #48059
movk x10, #48059, lsl #16
movk x10, #48059, lsl #32
movk x10, #48059, lsl #48
str x10, [x22]
str x10, [x22, #8]
mov x9, xzr
.LccB_loop:
add x10, x22, x9
dc cvac, x10
add x9, x9, #64
cmp x9, #4096
b.ne .LccB_loop
dsb sy
dmb sy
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
mov x9, xzr
.LivB_loop:
add x10, x22, x9
dc ivac, x10
add x9, x9, #64
cmp x9, #4096
b.ne .LivB_loop
dsb sy
dmb sy
ldr x10, [x22]
str x10, [x21, #0xa8]
ldr x10, [x22, #8]
str x10, [x21, #0xb0]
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
ldrb w7, [x13, #0x48]
uxtw x7, w7
orr x6, x6, x7, lsl #32
str x6, [x21, #184]
ldr w2, [x13, #0x3dc]
ldr w3, [x13, #0x3b8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #192]
ldr w2, [x13, #0x3bc]
ldr w3, [x13, #0x3c0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #200]
ldr w2, [x13, #0x3c4]
ldr w3, [x13, #0x3c8]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #208]
ldr w2, [x13, #0x3cc]
ldr w3, [x13, #0x3d0]
uxtw x2, w2
uxtw x3, w3
orr x6, x2, x3, lsl #32
str x6, [x21, #216]
ldr w2, [x13, #0x3d4]
uxtw x2, w2
str x2, [x21, #224]
movz x12, #45248
movk x12, #1, lsl #16
add x13, x20, x12
ldr x2, [x13, #0x3f0]
str x2, [x21, #0xe8]
ldr x2, [x13, #0x3f8]
str x2, [x21, #0xf0]
ldr x13, [x21, #0x10]
mov x0, x13
movz x16, #40244
add x16, x20, x16
blr x16
sxtw x10, w0
str x10, [x21, #0xf8]
movz x12, #45248
movk x12, #1, lsl #16
add x13, x20, x12
ldr x2, [x13, #0x3f0]
str x2, [x21, #0x100]
ldr x2, [x13, #0x3f8]
str x2, [x21, #0x108]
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
ldr w2, [x14, #0x50]
uxtw x2, w2
mov x14, x2
mov x9, xzr
.LivUTRD_loop:
add x10, x14, x9
dc ivac, x10
add x9, x9, #64
cmp x9, #4096
b.ne .LivUTRD_loop
dsb sy
dmb sy
ldr x10, [x14]
str x10, [x21, #0x138]
ldr x10, [x14, #8]
str x10, [x21, #0x140]
ldr x10, [x14, #16]
str x10, [x21, #0x148]
ldr x10, [x14, #32]
str x10, [x21, #0x150]
ldr x12, [x21, #0x20]
ldr x12, [x12, #8]
ldr x10, [x12]
str x10, [x21, #0x158]
ldr x10, [x12, #8]
str x10, [x21, #0x160]
movz x12, #43232
movk x12, #1, lsl #16
add x12, x20, x12
ldr x13, [x12]
str x13, [sp, #0x240]
movz x12, #312
ldr x14, [x13, x12]
str x14, [sp, #0x248]
mov w0, #2
movz x12, #37288
movk x12, #1, lsl #16
add x1, x20, x12
mov x2, xzr
add x3, sp, #0x210
add x4, sp, #0x218
str xzr, [sp, #0x210]
str xzr, [sp, #0x218]
ldr x14, [sp, #0x248]
blr x14
str x0, [x21, #0x170]
ldr x10, [sp, #0x210]
str x10, [x21, #0x178]
ldr x13, [sp, #0x240]
movz x12, #264
ldr x14, [x13, x12]
ldr x0, [x21, #0x18]
mov x1, xzr
mov x2, xzr
mov w3, #1
blr x14
str x0, [x21, #0x168]
movz x12, #312
ldr x14, [x13, x12]
movz x12, #59904
movk x12, #1, lsl #16
add x1, x20, x12
mov x2, xzr
add x3, sp, #0x220
add x4, sp, #0x228
str xzr, [sp, #0x220]
str xzr, [sp, #0x228]
blr x14
str x0, [x21, #0x180]
ldr x10, [sp, #0x220]
str x10, [x21, #0x188]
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
ldr x19, [sp, #0x280]
ldr x21, [sp, #0x288]
ldr x22, [sp, #0x290]
ldr x23, [sp, #0x298]
ldr x24, [sp, #0x2a0]
ldr x25, [sp, #0x2a8]
ldr x26, [sp, #0x2b0]
ldr x27, [sp, #0x2b8]
ldr x28, [sp, #0x2c0]
ldr x30, [sp, #0x2d0]
add sp, sp, #0x400
ret
