
.text
.global _start
_start:
    sub sp, sp, #0x200
    adr x20, _start
    movz x12, #35520
    movk x12, #1, lsl #16
    sub x20, x20, x12             // x20 = ImageBase
    movz x12, #47744
    movk x12, #1, lsl #16
    add x21, x20, x12             // x21 = DIAG

    // re-run 0xa928(d0_ctx) and 0xa328(d0_ctx) to get fresh results & return codes
    movz x12, #40240
    movk x12, #1, lsl #16
    add x12, x20, x12
    ldr x22, [x12]                // x22 = d0_ctx
    str x22, [x21, #0x10]

    cbz x22, skip_a_calls
    mov x0, x22
    bl 0xa928
    uxtw x10, w0
    str x10, [x21, #0x20]
    mov x0, x22
    bl 0xa328
    uxtw x10, w0
    str x10, [x21, #0x28]
    b after_a_calls
skip_a_calls:
    str xzr, [x21, #0x20]
    str xzr, [x21, #0x28]
after_a_calls:

    // hc fields: hc RVA = 0x1b0c0
    movz x12, #45248
    movk x12, #1, lsl #16
    add x13, x20, x12             // x13 = hc
    ldrb w2, [x13, #0x9a]
    ldrb w3, [x13, #0x89]
    ldrb w4, [x13, #0x88]
    ldrb w5, [x13, #0x94]
    orr x6, x2, x3, lsl #8
    orr x6, x6, x4, lsl #16
    orr x6, x6, x5, lsl #24
    str x6, [x21, #0x30]

    // 8 bLUEnable bytes at hc[0xc8 + i*0x14]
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

    // CR table: LUN i ctx at RVA 0x19370 + i*0x110, Handle at 0x19368 + i*0x110
    movz x12, #37744
    movk x12, #1, lsl #16
    add x13, x20, x12
    ldr x14, [x13]                // LUN0 ctx
    str x14, [x21, #0x40]
    ldr x14, [x13, #-8]           // LUN0 Handle (0x19368)
    str x14, [x21, #0x48]
    ldr x14, [x13, #0x110]        // LUN1 ctx (0x19370+0x110 = 0x19480)
    str x14, [x21, #0x50]

    // RPMB ctx global at RVA 0x19e40
    movz x12, #40512
    movk x12, #1, lsl #16
    add x12, x20, x12
    ldr x14, [x12]
    str x14, [x21, #0x58]

    // bitmask of non-null ctx for LUN 0..7 -> +0x78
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
    mov x12, #0x110
    add x13, x13, x12
    cmp x8, #8
    b.ne cr_loop
    str x7, [x21, #0x78]

    // GetCardInfo(0x9058) on d0_ctx into sp+0x20
    cbz x22, skip_9058
    mov x0, x22
    add x1, sp, #0x20
    bl 0x9058
    sxtw x10, w0
    str x10, [x21, #0x60]
    ldrb w2, [sp, #0x22]          // card_info+2 = bNumberLU
    ldr w3, [sp, #0x74]           // card_info+0x54 = LUN bitmask
    ldr w4, [sp, #0x4c]           // card_info+0x2c
    uxtw x3, w3
    uxtw x4, w4
    orr x6, x2, x3, lsl #8
    orr x6, x6, x4, lsl #40
    str x6, [x21, #0x68]
    b after_9058
skip_9058:
    str xzr, [x21, #0x60]
after_9058:

    // gBS LocateHandleBuffer: gBS pointer at RVA 0x1a8e0
    movz x12, #43232
    movk x12, #1, lsl #16
    add x12, x20, x12
    ldr x23, [x12]                // x23 = gBS
    ldr x24, [x23, #0x138]        // LocateHandleBuffer ptr

    // 1) BlockIo GUID at RVA 0x191a8
    mov w0, #2
    movz x12, #37288
    movk x12, #1, lsl #16
    add x1, x20, x12
    mov x2, xzr
    add x3, sp, #0xd0             // &count
    add x4, sp, #0xd8             // &handles_buf
    str xzr, [sp, #0xd0]
    str xzr, [sp, #0xd8]
    blr x24
    str x0, [x21, #0x80]
    ldr x10, [sp, #0xd0]
    str x10, [x21, #0x88]

    // Iterate handles via gBS->HandleProtocol (offset 0x98) -> count non-logical & capture first raw Media info
    ldr x25, [sp, #0xd8]          // handles array
    ldr x26, [sp, #0xd0]          // count
    mov x12, #0x98
    add x12, x23, x12
    ldr x22, [x12]                // x22 = HandleProtocol fn ptr (x22 no longer needed for d0_ctx)
    movz x12, #37288
    movk x12, #1, lsl #16
    add x27, x20, x12             // x27 = &BlockIoGuid

    mov x7, xzr                   // non-null bio count
    mov x6, xzr                   // raw non-logical & present count
    mov x28, xzr                  // first raw block_size
    mov x11, xzr                  // first raw last_block (keep in memory instead of x11 since clobbered by blr? x11 caller-saved -> store on stack!)
    str xzr, [sp, #0xf0]          // first raw last_block
    str xzr, [sp, #0xf8]          // first raw packed flags
    str xzr, [sp, #0x100]         // first raw bio ptr

    cmp x25, #0
    b.eq bio_iter_done
    mov x13, xzr                  // index i
bio_iter:
    cmp x13, x26
    b.hs bio_iter_done
    cmp x13, #64
    b.hs bio_iter_done
    ldr x0, [x25, x13, lsl #3]    // handles[i]
    mov x1, x27
    add x2, sp, #0x1d0
    str xzr, [sp, #0x1d0]
    blr x22
    cbnz x0, bio_next
    ldr x14, [sp, #0x1d0]         // bio*
    cbz x14, bio_next
    ldr x15, [x14, #8]            // media*
    cbz x15, bio_next
    add x7, x7, #1
    ldrb w3, [x15, #5]            // present
    ldrb w4, [x15, #6]            // logical
    cbz w3, bio_next
    cbnz w4, bio_next
    add x6, x6, #1
    cmp x6, #1
    b.ne bio_next
    str x14, [sp, #0x100]
    ldr w3, [x15, #0xc]           // block_size
    uxtw x3, w3
    str x3, [sp, #0x108]
    ldr x4, [x15, #0x18]          // last_block
    str x4, [sp, #0xf0]
    ldrb w3, [x15, #4]            // removable
    ldrb w5, [x15, #7]            // read_only
    orr x5, x3, x5, lsl #8
    str x5, [sp, #0xf8]
bio_next:
    add x13, x13, #1
    b bio_iter
bio_iter_done:
    str x7, [x21, #0x90]          // total BlockIo handles with valid bio+media
    str x6, [x21, #0x98]          // raw present non-logical BlockIo count
    ldr x10, [sp, #0x108]
    str x10, [x21, #0xa0]         // first raw block_size
    ldr x10, [sp, #0xf0]
    str x10, [x21, #0xa8]         // first raw last_block
    ldr x10, [sp, #0xf8]
    str x10, [x21, #0xb0]         // first raw (removable | read_only<<8)

    // 2) PartitionInfo GUID at RVA DIAG_RVA + 0x100 (= 0x1bb80)
    movz x12, #48000
    movk x12, #1, lsl #16
    add x1, x20, x12
    mov w0, #2
    mov x2, xzr
    add x3, sp, #0x120
    add x4, sp, #0x128
    str xzr, [sp, #0x120]
    str xzr, [sp, #0x128]
    ldr x24, [x23, #0x138]        // reload LocateHandleBuffer
    blr x24
    str x0, [x21, #0xb8]
    ldr x10, [sp, #0x120]
    str x10, [x21, #0xd0]

    // head & tail magic
    movz x12, #0x4431
    movk x12, #0x5653, lsl #16
    movk x12, #0x5546, lsl #32
    movk x12, #0x484b, lsl #48
    str x12, [x21, #0]
    movz x12, #0x454e
    movk x12, #0x444e, lsl #16
    movk x12, #0x4544, lsl #32
    movk x12, #0x4646, lsl #48
    str x12, [x21, #0xf0]

    add sp, sp, #0x200
    mov x0, xzr
    b 0x2cbc