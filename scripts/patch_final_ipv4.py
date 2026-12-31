p = '/root/work/instantnoodle-xnu/tools/nf/cell/instantnoodle_cell.c'
s = open(p).read()
old = 'static unsigned option_data6 = 2;       /* modem_data6: 0 no IPv6 session, 1 a second WDS client after the IPv4 call, 2 (default) the IPv6 call FIRST (the carrier profile\'s PDP type is IPv6: the modem makes IPv4 by 464XLAT on that PDN, and an IPv6 call after the IPv4 one fails, reason 0xec) */'
new = 'static unsigned option_data6 = 0;       /* modem_data6: 0 (default) the IPv4 session; 1 a second WDS client after the IPv4 call; 2 the IPv6 call FIRST (IPv6-only session, no IPv4 on en1 unless CLAT) */'
if old in s:
    s = s.replace(old, new, 1)
elif 'static unsigned option_data6 = 0;' in s:
    pass
else:
    raise SystemExit('option_data6 line not found')
old2 = '''\tif (packet[6] == 58 && length >= 48 && packet[40] == 134) {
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
if old2 in s:
    s = s.replace(old2, '', 1)
open(p, 'w').write(s)
print('final kernel patch applied')
