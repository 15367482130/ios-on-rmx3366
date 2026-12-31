import re, struct, sys


def u64(b, o):
    return struct.unpack_from('<Q', b, o)[0]


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def extract_strings(buf, base_off=0, minlen=8):
    out = []
    for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, buf):
        out.append((base_off + m.start(), m.group().decode('ascii', 'replace')))
    return out


def parse(path):
    b = open(path, 'rb').read()
    print(f'=== SNAPSHOT {path} ({len(b)} bytes) ===')
    if len(b) < 0x281000 or b[:8] != b'HKOSPK01':
        print('BAD HEADER MAGIC:', b[:16])
        return 1
    if len(b) >= 0x2c1000:
        lr = b[0xb0:0xf0].split(b'\0')[0].decode('latin1', 'replace')
        llen = u64(b, 0x88)
        print(f'last_result = {lr!r}, loader log_len = {llen}')
        lbuf = b[0x281000:0x281000 + min(llen, 0x40000)]
        with open(path + '.loader_log.txt', 'wb') as lf:
            lf.write(lbuf)
        print('=== LOADER OWN LOG (from log_buf) ===')
        txt = lbuf.decode('utf-8', 'replace')
        for line in txt.splitlines()[-120:]:
            print('  LD:', line)
        print('=== END LOADER OWN LOG ===')
    hit_pa = u64(b, 8)
    needle_off = u64(b, 16)
    pram_magic64 = u64(b, 24)
    tcr = u64(b, 32)
    ttbr0 = u64(b, 40)
    pages_scanned = u64(b, 48)
    win_start = u64(b, 56)
    total_size = u64(b, 64)
    slide = u64(b, 72)
    outbuf_va = u64(b, 80)
    print(f'hit_pa={hit_pa:#x} needle_off={needle_off:#x} win_start={win_start:#x}')
    print(f'pram first8={pram_magic64:#x} tcr={tcr:#x} ttbr0={ttbr0:#x}')
    print(f'pages_scanned={pages_scanned} slide={slide:#x} outbuf_va={outbuf_va:#x} total_size={total_size:#x}')

    # --- pram panic log ---
    pram = b[0x1000:0x1000 + 0x80000]
    eph_magic = u32(pram, 0)
    print(f'--- PRAM @0xa3f00000: eph_magic={eph_magic:#x} ({pram[:4]!r}) ---')
    if eph_magic == 0x46554E4B:  # FUNK
        off = u32(pram, 16)
        plen = u32(pram, 20)
        s_off = u32(pram, 24)
        s_len = u32(pram, 28)
        print(f'FUNK PANIC PRESENT: log_off={off:#x} log_len={plen:#x} stack_off={s_off:#x} stack_len={s_len:#x}')
        if off < 0x80000 and plen < 0x80000:
            txt = pram[off:off + plen].decode('utf-8', 'replace')
            print('=== PANIC TEXT ===')
            print(txt)
            open(path + '.panic.txt', 'w', encoding='utf-8').write(txt)
        if s_off and s_len and s_off + s_len <= 0x80000:
            open(path + '.stackshot.bin', 'wb').write(pram[s_off:s_off + s_len])
    else:
        ss = extract_strings(pram[:0x8000], 0, 8)
        if ss:
            print('pram strings (non-FUNK header):')
            for _, s in ss[:30]:
                print('  ', s)

    # --- loader_log window ---
    win = b[0x81000:0x81000 + 0x200000]
    print('--- LOADER LOG WINDOW ---')
    needle = b'ufs: native direct: entering self-offer path'
    real_idx = win.find(needle)
    print(f'needle expected at {needle_off:#x}, found at {real_idx:#x}')
    strs = extract_strings(win, 0, 6)
    # group into newline-separated-ish readable lines by offset proximity
    text_lines = []
    cur = b''
    prev_end = None
    for off, s in strs:
        sb = s.encode()
        if prev_end is not None and off - prev_end <= 4:
            cur += sb
        else:
            if cur:
                text_lines.append(cur.decode('latin1'))
            cur = sb
        prev_end = off + len(sb)
    if cur:
        text_lines.append(cur.decode('latin1'))

    interesting = [l for l in text_lines if any(k in l.lower() for k in (
        'ufs', 'native', 'diag', 'ring', 'pre-ring', 'panic', 'funk', 'error', 'abort', 'exception', 'var_store', 'darwin'))]
    print(f'total text chunks={len(text_lines)}, interesting={len(interesting)}; last 80 interesting:')
    for l in interesting[-80:]:
        print('  L:', l[:260])

    # Find [R0] markers and tick letters after last one
    r0_positions = [m.start() for m in re.finditer(rb'\[R0\]', win)]
    print('R0 marker count in window:', len(r0_positions))
    if r0_positions:
        last_r0 = r0_positions[-1]
        tail_raw = win[last_r0:last_r0 + 400]
        print('bytes after last [R0]:', repr(tail_raw[:200]))
        ticks = re.findall(rb'([A-Z]) ', tail_raw)
        print(f'TICKS SURVIVED AFTER DOORBELL: {len(ticks)} letters -> ~{len(ticks)*0.2:.1f}s, seq={b"".join(ticks).decode("ascii", "replace")[:40]}')
    # also search entire win for post-ring survived message
    for m in re.finditer(rb'post-ring 2s survived[^\x00\n]{0,40}', win):
        print('SURVIVED MSG:', m.group().decode('latin1'))
    return 0


if __name__ == '__main__':
    sys.exit(parse(sys.argv[1]))
