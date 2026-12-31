.text
.global _start
_start:
start_lbl:
sub sp, sp, #0x100
stp x19, x20, [sp, #0x80]
stp x21, x22, [sp, #0x90]
str x30, [sp, #0xa0]
adr x20, start_lbl
movz x12, #35008
movk x12, #1, lsl #16
movk x12, #0, lsl #32
movk x12, #0, lsl #48
sub x20, x20, x12
movz x12, #47744
movk x12, #1, lsl #16
movk x12, #0, lsl #32
movk x12, #0, lsl #48
add x21, x20, x12
ldr w22, [sp, #0x88]
tbnz w22, #7, wlun_check
movz x22, #36656
movk x22, #0, lsl #16
movk x22, #0, lsl #32
movk x22, #0, lsl #48
b cave1_done
wlun_check:
cmp w22, #0xd0
b.ne ret_wlun_ctx
mov x0, x19
movz x16, #43304
movk x16, #0, lsl #16
movk x16, #0, lsl #32
movk x16, #0, lsl #48
add x16, x20, x16
blr x16
uxtw x10, w0
str x10, [x21, #0xc0]
mov x0, x19
movz x16, #41768
movk x16, #0, lsl #16
movk x16, #0, lsl #32
movk x16, #0, lsl #48
add x16, x20, x16
blr x16
uxtw x10, w0
str x10, [x21, #0xc8]
ret_wlun_ctx:
movz x22, #36608
movk x22, #0, lsl #16
movk x22, #0, lsl #32
movk x22, #0, lsl #48
b cave1_done
cave1_done:
add x12, x20, x22
ldp x19, x20, [sp, #0x80]
ldp x21, x22, [sp, #0x90]
ldr x30, [sp, #0xa0]
add sp, sp, #0x100
br x12
