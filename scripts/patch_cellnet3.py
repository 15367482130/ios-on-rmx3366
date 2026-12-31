p = '/root/work/instantnoodle-xnu/tools/nf/cell/cell_net.c'
s = open(p).read()
old = """\t\t\tint err = in6_domifattach(n->ifp);
\t\t\tint llerr = -1;
\t\t\tprintf("net: en1 IPv6 attach: %d\\n", err);
\t\t\tif (err == 0 || err == EEXIST) {
\t\t\t\tllerr = in6_ifattach_aliasreq(n->ifp, NULL, NULL);
\t\t\t\tprintf("net: en1 IPv6 link-local: %d\\n", llerr);
\t\t\t}
"""
new = """\t\t\tint err = in6_domifattach(n->ifp);
\t\t\tint llerr = -1;
\t\t\tprintf("net: en1 IPv6 attach: %d\\n", err);
\t\t\tif (err == 0 || err == EEXIST) {
\t\t\t\tllerr = in6_ifattach_aliasreq(n->ifp, NULL, NULL);
\t\t\t\tprintf("net: en1 IPv6 link-local: %d\\n", llerr);
\t\t\t}
\t\t\t{
\t\t\t\terrno_t eerr = ifnet_set_eflags(n->ifp, 0x00000040, 0x00000040);
\t\t\t\tprintf("net: en1 accept_rtadv: %d\\n", eerr);
\t\t\t}
"""
if old not in s:
    raise SystemExit('anchor not found')
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('patched3')
