import lzma, struct
raw = open('raw-partdxe.bin', 'rb').read()
outer = raw[0xb0:0xb0 + 0x300000]
p2 = 0x10000
sec = p2 + 24
sz = outer[sec] | outer[sec+1] << 8 | outer[sec+2] << 16
stream = bytes(outer[sec+24:sec+sz])
inner = lzma.decompress(stream, format=lzma.FORMAT_ALONE)
fvlen = struct.unpack_from('<Q', inner, 8+32)[0]
hlen = struct.unpack_from('<H', inner, 8+0x30)[0]
extoff = struct.unpack_from('<H', inner, 8+0x34)[0]
extsz = struct.unpack_from('<I', inner, 8+extoff+16)[0]
p = 8 + ((extoff + extsz + 7) // 8 * 8)
print('fvlen', hex(fvlen), 'hlen', hlen, 'extsz', extsz, 'files start', hex(p))
while p + 24 <= 8 + fvlen:
    if inner[p:p+16] == b'\xff'*16:
        break
    fs = inner[p+20] | inner[p+21] << 8 | inner[p+22] << 16
    ftype = inner[p+18]; state = inner[p+23]
    secoff = p + 24
    ssz = inner[secoff] | inner[secoff+1] << 8 | inner[secoff+2] << 16
    stype = inner[secoff+3]
    ui = ''
    deps = b''
    q = secoff
    while q < secoff + ssz:
        h = inner[q] | inner[q+1] << 8 | inner[q+2] << 16
        st = inner[q+3]
        if st == 0x15:
            ui = inner[q+4:q+h].decode('utf-16le', 'replace')
        if st == 0x13:
            deps = inner[q+4:q+h]
        q += h
    print(f'  @{hex(p)} size={hex(fs)} type={ftype:#x} state={state:#x} sec0={stype:#x} ui={ui!r} depex={deps.hex()}')
    p += ((fs + 7) // 8) * 8
