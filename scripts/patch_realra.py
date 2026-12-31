p = '/root/work/instantnoodle-xnu/tools/nf/cell/instantnoodle_cell.c'
s = open(p).read()
if 'REAL RA[' not in s:
    old = '''\tmemset(frame, 0, 14);
\tmemcpy(frame, cl_mac, 6);
\tmemcpy(frame + 6, cl_router_mac, 6);
\tcl_put16(frame + 12, 0x86dd);
\tmemcpy(frame + 14, packet, length);
\tcl6.from_modem++;
\tif (cl6.from_modem <= 5) {
\t\tchar text[48];

\t\tcl6_hex(text, sizeof(text), packet + 8);
\t\tsay("modem: en1: IPv6: packet #%llu from the modem: %u bytes, next header %u, from %s\\n", cl6.from_modem, length, packet[6], text);
\t}
\tif (cl6.from_modem <= 5) {'''
    # actual code may not have memcpy(frame,0,14); look for exact block separately
    old = '''\tif (cl6.from_modem <= 5) {
\t\tchar text[48];

\t\tcl6_hex(text, sizeof(text), packet + 8);
\t\tsay("modem: en1: IPv6: packet #%llu from the modem: %u bytes, next header %u, from %s\\n", cl6.from_modem, length, packet[6], text);
\t}
'''
    new = '''\tif (cl6.from_modem <= 5) {
\t\tchar text[48];

\t\tcl6_hex(text, sizeof(text), packet + 8);
\t\tsay("modem: en1: IPv6: packet #%llu from the modem: %u bytes, next header %u, from %s\\n", cl6.from_modem, length, packet[6], text);
\t}
\tif (packet[6] == 58 && length >= 48 && packet[40] == 134) {
\t\tstatic unsigned ra_dump;

\t\tif (ra_dump < 2) {
\t\t\tra_dump++;
\t\t\tfor (uint32_t off = 0; off < length && off < 192; off += 32) {
\t\t\t\tchar hex[3 * 32 + 1];
\t\t\t\tuint32_t m = length - off < 32 ? length - off : 32;

\t\t\t\tfor (uint32_t i = 0; i < m; i++) {
\t\t\t\t\tsnprintf(hex + 3 * i, 4, "%02x ", packet[off + i]);
\t\t\t\t}
\t\t\t\tsay("modem: en1: REAL RA[%u] %u bytes +%u: %s\\n", ra_dump, length, off, hex);
\t\t\t}
\t\t}
\t}
'''
    if old not in s:
        raise SystemExit('anchor not found')
    s = s.replace(old, new, 1)
    open(p, 'w').write(s)
    print('patched cell real ra dump')
else:
    print('already')
