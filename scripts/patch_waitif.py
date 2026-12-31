p = '/root/work/instantnoodle-xnu/userland/src/net_test.m'
s = open(p).read()
if 'waitif' not in s:
    old = '''\t\t\t} else if (strcmp(step, "dhcp") == 0 && i + 1 < argc) {
\t\t\t\tdhcp(argv[++i]);'''
    new = '''\t\t\t} else if (strcmp(step, "waitif") == 0 && i + 2 < argc) {
\t\t\t\tconst char *interface = argv[++i];
\t\t\t\tdouble start = seconds(), limit = atof(argv[++i]);

\t\t\t\twhile (if_nametoindex(interface) == 0 && seconds() - start < limit) {
\t\t\t\t\tusleep(250000);
\t\t\t\t}
\t\t\t\tprintf("net_test: waitif %s: %s after %.1f s\\n", interface, if_nametoindex(interface) != 0 ? "there" : "NOT there", seconds() - start);
\t\t\t} else if (strcmp(step, "dhcp") == 0 && i + 1 < argc) {
\t\t\t\tdhcp(argv[++i]);'''
    if old not in s:
        raise SystemExit('main dhcp anchor not found')
    s = s.replace(old, new, 1)
    open(p, 'w').write(s)
    print('added waitif')
else:
    print('waitif already present')
