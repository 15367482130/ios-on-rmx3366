P = '/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_to_nir.c'
s = open(P).read()
if 'ap_out' in s:
    print('already switched')
    raise SystemExit(0)
old = 'static int ap_dbg(void)'
new = '''static FILE *ap_out(void) { static FILE *f; if (!f) f = fopen("/dev/console", "w"); return f ? f : stderr; }
static int ap_dbg(void)'''
assert s.count(old) == 1
s = s.replace(old, new)
n = s.count('fprintf(stderr, "AIRDBG')
s = s.replace('fprintf(stderr, "AIRDBG', 'fprintf(ap_out(), "AIRDBG')
open(P, 'w').write(s)
print('ap_out switched', n)