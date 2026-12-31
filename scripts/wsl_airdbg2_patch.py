P = '/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_to_nir.c'
s = open(P).read()
if 'AIRDBG CP' in s:
    print('already patched')
    raise SystemExit(0)


def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)

rep('#include <stdio.h>\n', '''#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <time.h>
static int ap_dbg(void) { static int v = -1; if (v < 0) { const char *n = getprogname(); v = (n && strstr(n, "CollectionsPoster")) ? 1 : 0; } return v; }
static long ap_ms(struct timespec *a, struct timespec *b) { return (long)((b->tv_sec - a->tv_sec) * 1000 + (b->tv_nsec - a->tv_nsec) / 1000000); }
''')

rep('''           struct air_shader_info *info, const char **error)
{
   uint8_t key[20];
   char path[256];
   const bool cached = info && air_cache_key(bitcode, size, entry_point, options, key) &&
                       air_cache_path(key, "", path, sizeof(path));
   if (cached) {
      nir_shader *found = air_cache_load(mem_ctx, path, nir_options, info);
      if (found)
         return found;
   }
''', '''           struct air_shader_info *info, const char **error)
{
   uint8_t key[20];
   char path[256];
   struct timespec ap0, ap1, ap2, ap3;
   if (ap_dbg()) { clock_gettime(CLOCK_MONOTONIC, &ap0); fprintf(stderr, "AIRDBG CP: enter entry=%s size=%zu info=%d\\n", entry_point ? entry_point : "?", size, info != NULL); }
   const bool cached = info && air_cache_key(bitcode, size, entry_point, options, key) &&
                       air_cache_path(key, "", path, sizeof(path));
   if (cached) {
      nir_shader *found = air_cache_load(mem_ctx, path, nir_options, info);
      if (found) {
         if (ap_dbg()) { struct timespec apx; clock_gettime(CLOCK_MONOTONIC, &apx); fprintf(stderr, "AIRDBG CP: cache HIT entry=%s after %ld ms\\n", entry_point ? entry_point : "?", ap_ms(&ap0, &apx)); }
         return found;
      }
   }
   if (ap_dbg()) fprintf(stderr, "AIRDBG CP: cache %s key ok=%d\\n", cached ? "MISS" : "NONE", cached);
''')

rep('''   attr_interface_only = expected;
   nir_shader *nir = translate_module(mem_ctx, bitcode, size, entry_point, options, nir_options, info, error);
   attr_learning = NULL;
   attr_interface_only = false;
   if (nir && (expected || attr_asked)) {
      ralloc_free(nir);
      attr_answers = table;
      nir = translate_module(mem_ctx, bitcode, size, entry_point, options, nir_options, info, error);
      attr_answers = NULL;
   }
   ralloc_free(table);
   if (cached && nir) {
      memcpy(info->cache_key, key, sizeof(key));
      air_cache_store(path, nir, info);
   }
   return nir;
}''', '''   attr_interface_only = expected;
   struct timespec ap_p1s, ap_p2s;
   clock_gettime(CLOCK_MONOTONIC, &ap_p1s);
   nir_shader *nir = translate_module(mem_ctx, bitcode, size, entry_point, options, nir_options, info, error);
   clock_gettime(CLOCK_MONOTONIC, &ap1);
   if (ap_dbg()) fprintf(stderr, "AIRDBG CP: pass1 done %ld ms ok=%d expected=%d asked=%d\\n", ap_ms(&ap_p1s, &ap1), nir != NULL, expected, attr_asked);
   attr_learning = NULL;
   attr_interface_only = false;
   if (nir && (expected || attr_asked)) {
      ralloc_free(nir);
      attr_answers = table;
      clock_gettime(CLOCK_MONOTONIC, &ap_p2s);
      nir = translate_module(mem_ctx, bitcode, size, entry_point, options, nir_options, info, error);
      clock_gettime(CLOCK_MONOTONIC, &ap2);
      if (ap_dbg()) fprintf(stderr, "AIRDBG CP: pass2 done %ld ms ok=%d\\n", ap_ms(&ap_p2s, &ap2), nir != NULL);
      attr_answers = NULL;
   }
   ralloc_free(table);
   if (cached && nir) {
      memcpy(info->cache_key, key, sizeof(key));
      clock_gettime(CLOCK_MONOTONIC, &ap3);
      air_cache_store(path, nir, info);
      struct timespec ap4; clock_gettime(CLOCK_MONOTONIC, &ap4);
      if (ap_dbg()) fprintf(stderr, "AIRDBG CP: cached store %ld ms\\n", ap_ms(&ap3, &ap4));
   }
   if (ap_dbg()) { struct timespec apn; clock_gettime(CLOCK_MONOTONIC, &apn); fprintf(stderr, "AIRDBG CP: return entry=%s total %ld ms ok=%d\\n", entry_point ? entry_point : "?", ap_ms(&ap0, &apn), nir != NULL); }
   return nir;
}''')

open(P, 'w').write(s)
print('patched ok', len(s))