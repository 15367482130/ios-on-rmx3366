#!/usr/bin/env python3
# b25: AIR debug prints for every process (prog+pid in each line), plus the cache key hex
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_to_nir.c"
s = open(M, "r", errors="replace").read()
if "HK_ALLDBG" in s:
    print("already applied")
    raise SystemExit(0)
old = 'v = (n && (strstr(n, "Poster") || strstr(n, "Collection") || strstr(n, "poster"))) ? 1 : 0; } return v; }'
assert old in s
new = 'v = 1; } return v; } /* HK_ALLDBG */'
s = s.replace(old, new, 1)
# key print on the cache decision line
old2 = '''   if (ap_dbg()) fprintf(ap_out(), "AIRDBG CP: cache %s key ok=%d\\n", cached ? "MISS" : "NONE", cached);'''
assert old2 in s
new2 = '''   {
      char hx[41] = "?";
      _mesa_sha1_format(hx, key);
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG CP[%s %d]: cache %s key ok=%d hash=%.12s\\n", getprogname() ? getprogname() : "?", (int)getpid(), cached ? "MISS" : "NONE", cached, hx);
   }'''
s = s.replace(old2, new2, 1)
open(M, "w").write(s)
print("patched")