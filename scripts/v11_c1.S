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
sub x20, x20, x12
movz x12, #55296
movk x12, #1, lsl #16
add x21, x20, x12
ldr w22, [sp, #0x88]
tbnz w22, #7, wlun_check
movz x22, #36656
b cave1_done
wlun_check:
cmp w22, #0xd0
b.ne ret_wlun_ctx
mov x0, x19
movz x16, #43304
add x16, x20, x16
blr x16
uxtw x10, w0
str x10, [x21, #0x198]
mov x0, x19
movz x16, #41768
add x16, x20, x16
blr x16
uxtw x10, w0
str x10, [x21, #0x190]
ret_wlun_ctx:
movz x22, #36608
b cave1_done
cave1_done:
add x12, x20, x22
ldp x19, x20, [sp, #0x80]
ldp x21, x22, [sp, #0x90]
ldr x30, [sp, #0xa0]
add sp, sp, #0x100
br x12
