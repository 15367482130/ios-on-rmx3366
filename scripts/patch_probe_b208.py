p = "/tmp/csdprobe.m"
s = open(p).read()

s = s.replace(
    "extern int backtrace(void **, int);",
    "extern int backtrace(void **, int);\nextern void backtrace_symbols_fd(void *const *, int, int);",
)

old_alarm = '''    for (int i = 0; i < n; i++) {
        len = snprintf(line, sizeof(line), "CSCALARM %02d %p\\n", i, bt[i]);
        if (fd >= 0) write(fd, line, len);
    }
    if (fd >= 0) close(fd);'''
new_alarm = '''    for (int i = 0; i < n; i++) {
        len = snprintf(line, sizeof(line), "CSCALARM %02d %p\\n", i, bt[i]);
        if (fd >= 0) write(fd, line, len);
    }
    if (fd >= 0) {
        backtrace_symbols_fd(bt, n, fd);
        close(fd);
    }'''
assert old_alarm in s
s = s.replace(old_alarm, new_alarm)

insert = '''
static id (*orig_push_shared)(id, SEL) = NULL;
static id gDummyPush = nil;
static id probe_push_shared(id self, SEL _cmd) {
    if (!gDummyPush) {
        Class C = objc_getClass("IDSPushHandler");
        gDummyPush = class_createInstance(C, 0);
        plog("CSDPROBE IDSPushHandler sharedInstance STUB cls=%p dummy=%p\\n", C, gDummyPush);
    }
    return gDummyPush;
}
static void hook_class_method(Class C, SEL sel, IMP replacement, IMP *out_old) {
    Method m = class_getClassMethod(C, sel);
    if (!m) { plog("CSDPROBE class-hook missing class=%s sel=%s\\n", class_getName(C), sel_getName(sel)); return; }
    IMP old = method_setImplementation(m, replacement);
    *out_old = old;
    plog("CSDPROBE class-hook ok class=%s sel=%s old=%p\\n", class_getName(C), sel_getName(sel), old);
}
'''
marker = "typedef struct { Class cls; IMP old; const char *name; } hook_ent;"
assert marker in s
s = s.replace(marker, insert + "\n" + marker)

hook = '''
    Class PH = objc_getClass("IDSPushHandler");
    plog("CSDPROBE IDSPushHandler class=%p\\n", PH);
    if (PH) hook_class_method(PH, @selector(sharedInstance), (IMP)probe_push_shared, (IMP *)&orig_push_shared);
'''
marker2 = '    hook_sel_everywhere("makeLocalRouteController", (IMP)probe_route_ret);'
assert marker2 in s
s = s.replace(marker2, hook + "\n" + marker2)

open(p, "w").write(s)
print("patched ok", "probe_push_shared" in s, "backtrace_symbols_fd" in s)
