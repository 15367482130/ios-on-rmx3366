p = '/root/work/instantnoodle-xnu/userland/src/net_test.m'
s = open(p).read()
if 'static char service_id[128];' not in s:
    s = s.replace('extern CFRunLoopSourceRef SCDynamicStoreCreateRunLoopSource(SCDynamicStoreRef store, CFIndex order);\n' if False else 'extern CFRunLoopSourceRef SCDynamicStoreCreateRunLoopSource(CFAllocatorRef allocator, SCDynamicStoreRef store, CFIndex order);\n',
        'extern CFRunLoopSourceRef SCDynamicStoreCreateRunLoopSource(CFAllocatorRef allocator, SCDynamicStoreRef store, CFIndex order);\nextern Boolean SCDynamicStoreSetValue(SCDynamicStoreRef store, CFStringRef key, CFPropertyListRef value);\n\nstatic char service_id[128];\n', 1)
    old = '''\t\tmessage.reply.service[sizeof(message.reply.service) - 1] = 0;
\t\tprintf("net_test: dhcp: IPConfiguration says of \\"setservice %s DHCP\\": %d (%s), service %s\\n", interface, status,
\t\t    status >= 0 && status < 8 ? statuses[status] : "?", message.reply.service);
\t}
}
'''
    new = '''\t\tmessage.reply.service[sizeof(message.reply.service) - 1] = 0;
\t\tstrlcpy(service_id, message.reply.service, sizeof(service_id));
\t\tprintf("net_test: dhcp: IPConfiguration says of \\"setservice %s DHCP\\": %d (%s), service %s\\n", interface, status,
\t\t    status >= 0 && status < 8 ? statuses[status] : "?", message.reply.service);
\t}
}

/* Put the DNS servers and the en1 IPv6 service into configd's dynamic store, the way configd
 * would if it had seen the Router Advertisement and built the service itself. */
static void
setdns(const char *server1, const char *server2)
{
\tSCDynamicStoreRef session = SCDynamicStoreCreate(NULL, CFSTR("net_test dns"), NULL, NULL);
\tNSMutableArray *servers = [NSMutableArray array];
\tNSMutableDictionary *v6 = nil;
\tCFPropertyListRef existing;

\tif (session == NULL) {
\t\tprintf("net_test: dns: no session with configd\\n");
\t\treturn;
\t}
\tif (server1 != NULL && server1[0] != 0) {
\t\t[servers addObject:@(server1)];
\t}
\tif (server2 != NULL && server2[0] != 0) {
\t\t[servers addObject:@(server2)];
\t}
\tNSDictionary *dns = @{ @"ServerAddresses": servers };
\tBoolean ok = SCDynamicStoreSetValue(session, CFSTR("State:/Network/Global/DNS"), (__bridge CFPropertyListRef)dns);
\tprintf("net_test: dns: Global/DNS %s with %lu server(s)\\n", ok ? "set" : "REFUSED", (unsigned long)servers.count);
\tif (service_id[0] != 0) {
\t\tNSString *prefix = [NSString stringWithFormat:@"Service/%s", service_id];
\t\tNSString *setup = [@"Setup:/Network/" stringByAppendingString:prefix];
\t\tNSString *state = [@"State:/Network/" stringByAppendingString:prefix];

\t\tSCDynamicStoreSetValue(session, (__bridge CFStringRef)[setup stringByAppendingString:@""],
\t\t    (__bridge CFPropertyListRef)@{ @"UserDefinedName": @"Cellular" });
\t\tSCDynamicStoreSetValue(session, (__bridge CFStringRef)[setup stringByAppendingString:@"/Interface"],
\t\t    (__bridge CFPropertyListRef)@{ @"DeviceName": @"en1", @"Type": @"Ethernet", @"Hardware": @"Ethernet" });
\t\tSCDynamicStoreSetValue(session, (__bridge CFStringRef)[setup stringByAppendingString:@"/IPv4"],
\t\t    (__bridge CFPropertyListRef)@{ @"ConfigMethod": @"DHCP" });
\t\tSCDynamicStoreSetValue(session, (__bridge CFStringRef)[setup stringByAppendingString:@"/IPv6"],
\t\t    (__bridge CFPropertyListRef)@{ @"ConfigMethod": @"Automatic" });
\t\tok = SCDynamicStoreSetValue(session, (__bridge CFStringRef)[state stringByAppendingString:@"/DNS"],
\t\t    (__bridge CFPropertyListRef)dns);
\t\tprintf("net_test: dns: service DNS %s\\n", ok ? "set" : "REFUSED");
\t\texisting = SCDynamicStoreCopyValue(session, CFSTR("State:/Network/Interface/en1/IPv6"));
\t\tif (existing != NULL) {
\t\t\tv6 = [CFBridgingRelease(existing) mutableCopy];
\t\t\tv6[@"InterfaceName"] = @"en1";
\t\t\tv6[@"Router"] = @"fe80::1";
\t\t\tok = SCDynamicStoreSetValue(session, (__bridge CFStringRef)[state stringByAppendingString:@"/IPv6"],
\t\t\t    (__bridge CFPropertyListRef)v6);
\t\t\tprintf("net_test: dns: service IPv6 %s (%lu addresses)\\n", ok ? "set" : "REFUSED",
\t\t\t    (unsigned long)[v6[@"Addresses"] count]);
\t\t}
\t\tNSDictionary *global = @{ @"PrimaryService": @(service_id), @"PrimaryInterface": @"en1" };
\t\tok = SCDynamicStoreSetValue(session, CFSTR("State:/Network/Global/IPv4"), (__bridge CFPropertyListRef)global);
\t\tprintf("net_test: dns: Global/IPv4 %s\\n", ok ? "set" : "REFUSED");
\t\tSCDynamicStoreSetValue(session, CFSTR("State:/Network/Global/IPv6"), (__bridge CFPropertyListRef)global);
\t}
\tCFRelease(session);
}
'''
    if old not in s:
        raise SystemExit('dhcp tail not found')
    s = s.replace(old, new, 1)
    old2 = '''\t\t\t} else if (strcmp(step, "reach") == 0 && i + 1 < argc) {
\t\t\t\treach(argv[++i]);'''
    new2 = '''\t\t\t} else if (strcmp(step, "dns") == 0 && i + 2 < argc) {
\t\t\t\tsetdns(argv[i + 1], argv[i + 2]);
\t\t\t\ti += 2;
\t\t\t} else if (strcmp(step, "reach") == 0 && i + 1 < argc) {
\t\t\t\treach(argv[++i]);'''
    if old2 not in s:
        raise SystemExit('main anchor not found')
    s = s.replace(old2, new2, 1)
    open(p, 'w').write(s)
    print('patched net_test')
else:
    print('already patched')
