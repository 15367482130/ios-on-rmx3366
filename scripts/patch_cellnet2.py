p = '/root/work/instantnoodle-xnu/tools/nf/cell/cell_net.c'
s = open(p).read()
old_inc = '#include <netinet/in.h>\n'
new_inc = '#include <netinet/in.h>\n#include <netinet6/in6_ifattach.h>\n'
if '#include <netinet6/in6_ifattach.h>' not in s:
    if old_inc not in s:
        raise SystemExit('include anchor not found')
    s = s.replace(old_inc, new_inc, 1)
old = """\tn->up = up;
\tif (unit == 1) {
\t\tifnet_set_flags(n->ifp, up ? (IFF_UP | IFF_RUNNING) : 0, IFF_UP | IFF_RUNNING);
\t}
\tprintf("net: en%u's link (%s) is %s\\n", n->unit, n->link->name, up ? "up" : "down");
\tnet_link_event(n->ifp, up ? KEV_DL_LINK_ON : KEV_DL_LINK_OFF);"""
new = """\tn->up = up;
\tif (unit == 1) {
\t\tifnet_set_flags(n->ifp, up ? (IFF_UP | IFF_RUNNING) : 0, IFF_UP | IFF_RUNNING);
\t\tif (up) {
\t\t\tint err = in6_domifattach(n->ifp);
\t\t\tint llerr = -1;
\t\t\tprintf("net: en1 IPv6 attach: %d\\n", err);
\t\t\tif (err == 0 || err == EEXIST) {
\t\t\t\tllerr = in6_ifattach_aliasreq(n->ifp, NULL, NULL);
\t\t\t\tprintf("net: en1 IPv6 link-local: %d\\n", llerr);
\t\t\t}
\t\t}
\t}
\tprintf("net: en%u's link (%s) is %s\\n", n->unit, n->link->name, up ? "up" : "down");
\tnet_link_event(n->ifp, up ? KEV_DL_LINK_ON : KEV_DL_LINK_OFF);"""
if old not in s:
    raise SystemExit('old block not found')
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('patched2')
