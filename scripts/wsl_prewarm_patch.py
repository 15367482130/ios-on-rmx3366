#!/usr/bin/env python3
# b27: prewarm VTMTSComputeFunction's two specializations inside SpringBoard so that
# CollectionsPoster (killed at 5 s if it hasn't checked in) finds them in /var/tmp/hk-air.
import re

SRC = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
A = "/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/vt_const_A.txt"
B = "/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/vt_const_B.txt"

def table(path, name):
    out = ["static const struct rwa_function_constant %s[] = {" % name]
    n = 0
    for line in open(path).read().replace("\n", ";").split(";"):
        line = line.strip()
        if not line:
            continue
        i, b, hi = line.split(",")
        out.append("\t{ 0x%xu, 0x%xull, 0x%xull }," % (int(i), int(b, 16), int(hi, 16)))
        n += 1
    out.append("};")
    return "\n".join(out), n

ta, na = table(A, "hk_vt_consts_a")
tb, nb = table(B, "hk_vt_consts_b")
print("tables:", na, nb)

s = open(SRC, "r", errors="replace").read()
if "HK_PREWARM_VT" in s:
    print("prewarm already applied")
    raise SystemExit(0)

decl = "struct rwa_device *\nrwa_device_open(char *why, size_t why_size)\n{"
assert decl in s
s = s.replace(decl, "static void hk_prewarm_kick(struct rwa_device *device); /* HK_PREWARM_VT */\n\n" + decl, 1)

hook_old = "   pthread_mutex_unlock(&open_lock);\n   return device;"
assert hook_old in s
s = s.replace(hook_old, "   pthread_mutex_unlock(&open_lock);\n   hk_prewarm_kick(device); /* HK_PREWARM_VT */\n   return device;", 1)

impl = r'''
/* HK_PREWARM_VT: CollectionsPoster's first VTMTSComputeFunction translation takes 2-5 s and
 * the extension is killed 5 s after spawn if it has not checked in. Translate both
 * specializations in a process that is not on that clock (SpringBoard) so they are in
 * /var/tmp/hk-air when it asks. */
''' + ta + "\n" + tb + r'''

static void
hk_prewarm_say(const char *fmt, ...)
{
   FILE *f = fopen("/dev/console", "w");
   va_list ap;

   if (!f)
      return;
   va_start(ap, fmt);
   vfprintf(f, fmt, ap);
   va_end(ap);
   fclose(f);
}

static void *
hk_prewarm_thread(void *arg)
{
   struct rwa_device *device = arg;
   const char *path = "/redwood/System/Library/Frameworks/VideoToolbox.framework/default.metallib";
   FILE *f = fopen(path, "rb");
   long sz;
   void *data = NULL;
   void *ctx = NULL;
   struct air_metallib lib;
   const char *err = NULL;

   if (!f) {
      hk_prewarm_say("prewarm: cannot open %s\n", path);
      return NULL;
   }
   fseek(f, 0, SEEK_END);
   sz = ftell(f);
   fseek(f, 0, SEEK_SET);
   data = sz > 0 ? malloc((size_t)sz) : NULL;
   if (!data || fread(data, 1, (size_t)sz, f) != (size_t)sz) {
      hk_prewarm_say("prewarm: cannot read %s (%ld)\n", path, sz);
      goto out;
   }
   ctx = ralloc_context(NULL);
   if (!air_metallib_parse(ctx, data, (size_t)sz, &lib, &err)) {
      hk_prewarm_say("prewarm: metallib parse: %s\n", err ? err : "?");
      goto out;
   }
   hk_prewarm_say("prewarm: metallib %ld bytes, %u functions\n", sz, lib.num_functions);
   for (unsigned i = 0; i < lib.num_functions; i++) {
      struct air_metallib_function *fn = &lib.functions[i];

      if (!fn->name || strcmp(fn->name, "VTMTSComputeFunction") != 0)
         continue;
      hk_prewarm_say("prewarm: found %s bitcode %zu\n", fn->name, fn->bitcode_size);
      for (int t = 0; t < 2; t++) {
         const struct rwa_function_constant *tab = t == 0 ? hk_vt_consts_a : hk_vt_consts_b;
         unsigned cnt = t == 0 ? (unsigned)(sizeof(hk_vt_consts_a) / sizeof(hk_vt_consts_a[0]))
                               : (unsigned)(sizeof(hk_vt_consts_b) / sizeof(hk_vt_consts_b[0]));
         struct rwa_compute_info info;
         char why[256] = "";
         uint64_t t0 = rwa_now_us();
         struct rwa_compute *c = rwa_compute_create_constants(device, fn->bitcode, fn->bitcode_size,
                                                              "VTMTSComputeFunction", tab, cnt, &info,
                                                              why, sizeof(why));

         hk_prewarm_say("prewarm: table %c %s after %llu ms %s\n", t == 0 ? 'A' : 'B',
                        c ? "ok" : "FAILED", (unsigned long long)((rwa_now_us() - t0) / 1000),
                        c ? "" : why);
         rwa_compute_destroy(c);
      }
   }
out:
   ralloc_free(ctx);
   free(data);
   fclose(f);
   return NULL;
}

static void
hk_prewarm_kick(struct rwa_device *device)
{
   static int once;
   const char *n = getprogname();
   pthread_t th;

   if (once || !n || strcmp(n, "SpringBoard") != 0)
      return;
   once = 1;
   if (pthread_create(&th, NULL, hk_prewarm_thread, device) == 0)
      pthread_detach(th);
   else
      hk_prewarm_say("prewarm: pthread_create failed\n");
}

'''

marker = "int\nrwa_dispatch(struct rwa_compute *compute, const struct rwa_bindings *bindings,"
assert marker in s
s = s.replace(marker, impl + marker, 1)
open(SRC, "w").write(s)
print("prewarm injected")

# air_to_nir.c: ap_dbg should print for SpringBoard too
M2 = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_to_nir.c"
t = open(M2, "r", errors="replace").read()
old = "v = 1; } return v; } /* HK_ALLDBG */"
if old in t:
    new = 'v = (n && (strstr(n, "Poster") || strstr(n, "Collection") || strstr(n, "poster") || strstr(n, "SpringBoard"))) ? 1 : 0; } return v; } /* HK_ALLDBG */'
    t = t.replace(old, new, 1)
    open(M2, "w").write(t)
    print("ap_dbg narrowed to Poster/Collection/SpringBoard")
else:
    print("ap_dbg pattern not found (already narrowed?)")