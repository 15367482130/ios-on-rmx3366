P = '/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_to_nir.c'
s = open(P).read()
old = '''static int ap_dbg(void) { static int v = -1; if (v < 0) { const char *n = getprogname(); v = (n && strstr(n, "CollectionsPoster")) ? 1 : 0; } return v; }'''
new = '''static int ap_dbg(void) { static int v = -1; if (v < 0) { const char *n = getprogname(); fprintf(stderr, "AIRDBG CP: first-call prog=%s pid=%d\\n", n ? n : "(null)", (int)getpid()); v = (n && (strstr(n, "Poster") || strstr(n, "Collection") || strstr(n, "poster"))) ? 1 : 0; } return v; }'''
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
old2 = '#include <time.h>\nstatic int ap_dbg'
assert s.count(old2) == 1
s = s.replace(old2, '#include <time.h>\n#include <unistd.h>\nstatic int ap_dbg')
open(P, 'w').write(s)
print('patched2 ok')