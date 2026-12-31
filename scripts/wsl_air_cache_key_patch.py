#!/usr/bin/env python3
# b24: make the air_to_nir disk cache key independent of the library's UUID / mtime,
# so entries written in /private/var/tmp/hk-air keep hitting across rebuilt libs
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_to_nir.c"
s = open(M, "r", errors="replace").read()
if "HK_STABLE_CACHE_KEY" in s:
    print("cache key already patched")
    raise SystemExit(0)
old = "   if (dladdr((const void *)air_cache_key, &self) && self.dli_fbase) {"
assert old in s
new = "   if (0 && dladdr((const void *)air_cache_key, &self) && self.dli_fbase) { /* HK_STABLE_CACHE_KEY */"
s = s.replace(old, new, 1)
old2 = "   if (!named) {\n      if (dladdr((const void *)air_cache_key, &self) && self.dli_fname)"
assert old2 in s
s = s.replace(old2, "   named = true; /* HK_STABLE_CACHE_KEY */\n   if (!named) {\n      if (dladdr((const void *)air_cache_key, &self) && self.dli_fname)", 1)
open(M, "w").write(s)
print("cache key patched")