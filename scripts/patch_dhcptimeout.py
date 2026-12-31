p = '/root/work/instantnoodle-xnu/userland/src/net_test.m'
s = open(p).read()
old = '\tmach_port_t server = MACH_PORT_NULL, reply_port = mig_get_reply_port();\n'
new = '''\tmach_port_t server = MACH_PORT_NULL, reply_port = mig_get_reply_port();
\t{
\t\tdouble start = seconds();
\t\twhile (!interface_present(interface) && seconds() - start < 240.0) {
\t\t\tusleep(250000);
\t\t}
\t\tprintf("net_test: dhcp: %s %s after %.1f s\\n", interface, interface_present(interface) ? "is there" : "never appeared", seconds() - start);
\t\tfflush(stdout);
\t}
'''
if 'never appeared' not in s:
    if old not in s:
        raise SystemExit('dhcp anchor missing')
    s = s.replace(old, new, 1)
old2 = '''\tresult = mach_msg(&message.request.head, MACH_SEND_MSG | MACH_RCV_MSG, sizeof(message.request), sizeof(message), reply_port,
\t    MACH_MSG_TIMEOUT_NONE, MACH_PORT_NULL);
'''
new2 = '''\tresult = mach_msg(&message.request.head, MACH_SEND_MSG | MACH_RCV_MSG | MACH_RCV_TIMEOUT, sizeof(message.request), sizeof(message), reply_port,
\t    8000, MACH_PORT_NULL);
'''
if old2 in s:
    s = s.replace(old2, new2, 1)
open(p, 'w').write(s)
print('dhcp wait+timeout patched')
