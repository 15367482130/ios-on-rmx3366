p = '/root/work/instantnoodle-xnu/tools/nf/cell/cell_net.c'
s = open(p).read()
old = "\tn->up = up;\n\tprintf(\"net: en%u's link (%s) is %s\\n\", n->unit, n->link->name, up ? \"up\" : \"down\");\n\tnet_link_event(n->ifp, up ? KEV_DL_LINK_ON : KEV_DL_LINK_OFF);"
new = "\tn->up = up;\n\tif (unit == 1) {\n\t\tifnet_set_flags(n->ifp, up ? (IFF_UP | IFF_RUNNING) : 0, IFF_UP | IFF_RUNNING);\n\t}\n\tprintf(\"net: en%u's link (%s) is %s\\n\", n->unit, n->link->name, up ? \"up\" : \"down\");\n\tnet_link_event(n->ifp, up ? KEV_DL_LINK_ON : KEV_DL_LINK_OFF);"
if old not in s:
    raise SystemExit('old not found')
open(p, 'w').write(s.replace(old, new, 1))
print('patched')
