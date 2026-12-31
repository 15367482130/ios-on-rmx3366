p = '/root/work/instantnoodle-xnu/userland/src/net_test.m'
s = open(p).read()
old = '''\t\t\t} else if (strcmp(step, "waitif") == 0 && i + 2 < argc) {
\t\t\t\tconst char *interface = argv[++i];
\t\t\t\tdouble start = seconds(), limit = atof(argv[++i]);

\t\t\t\twhile (if_nametoindex(interface) == 0 && seconds() - start < limit) {
\t\t\t\t\tusleep(250000);
\t\t\t\t}
\t\t\t\tprintf("net_test: waitif %s: %s after %.1f s\\n", interface, if_nametoindex(interface) != 0 ? "there" : "NOT there", seconds() - start);
'''
new = '''\t\t\t} else if (strcmp(step, "waitif") == 0 && i + 2 < argc) {
\t\t\t\tconst char *interface = argv[++i];
\t\t\t\tdouble start = seconds(), limit = atof(argv[++i]);
\t\t\t\tbool present = false;

\t\t\t\twhile (!(present = interface_present(interface)) && seconds() - start < limit) {
\t\t\t\t\tusleep(250000);
\t\t\t\t}
\t\t\t\tprintf("net_test: waitif %s: %s after %.1f s\\n", interface, present ? "there" : "NOT there", seconds() - start);
\t\t\t\tfflush(stdout);
'''
if old not in s:
    raise SystemExit('waitif block not found')
s = s.replace(old, new, 1)
helper = '''static bool
interface_present(const char *name)
{
\tstruct ifaddrs *list, *a;
\tbool found = false;

\tif (getifaddrs(&list) != 0) {
\t\treturn false;
\t}
\tfor (a = list; a != NULL; a = a->ifa_next) {
\t\tif (a->ifa_name != NULL && strcmp(a->ifa_name, name) == 0) {
\t\t\tfound = true;
\t\t\tbreak;
\t\t}
\t}
\tfreeifaddrs(list);
\treturn found;
}

int
main(int argc, char **argv)
'''
s = s.replace('int\nmain(int argc, char **argv)\n', helper, 1)
open(p, 'w').write(s)
print('waitif uses getifaddrs')
