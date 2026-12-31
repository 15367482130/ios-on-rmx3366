
.text
.global _start
_start:
    tbnz w20, #7, wlun
    b 0x8f30

wlun:
    cmp w20, #0xd0
    b.ne ret_ctx
    mov x0, x19
    bl 0xa928
    uxtw x10, w0
    adr x9, _start
    movz x12, #35008
    movk x12, #1, lsl #16
    sub x9, x9, x12               // ImageBase in x9 (a928/a328 preserve x19,x20; x9 caller-saved, compute AFTER calls)
    movz x12, #47744
    movk x12, #1, lsl #16
    add x9, x9, x12               // x9 = DIAG runtime
    str x10, [x9, #0xc0]          // Cave1 a928 result -> +0xc0

    mov x0, x19
    bl 0xa328
    uxtw x10, w0
    adr x9, _start
    movz x12, #35008
    movk x12, #1, lsl #16
    sub x9, x9, x12
    movz x12, #47744
    movk x12, #1, lsl #16
    add x9, x9, x12
    str x10, [x9, #0xc8]          // Cave1 a328 result -> +0xc8

ret_ctx:
    b 0x8f00