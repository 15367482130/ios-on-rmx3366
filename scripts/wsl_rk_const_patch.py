#!/usr/bin/env python3
# b26: print the function-constant table the caller gave (CollectionsPoster only, via RK gating)
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "rk: const" in s:
    print("already")
    raise SystemExit(0)
old = '   RK("rk: compute_create entry=%s size=%zu given=%u is_given=%u stitched=%u\\n", entry ? entry : "?", size, given_count, is_given, stitched_count);'
assert old in s
new = old + '''
   if (given && is_given && rk_on()) {
      for (unsigned rk_i = 0; rk_i < given_count && rk_i < 256; rk_i++)
         RK("rk: const %u %u %llx %llx\\n", rk_i, given[rk_i].index,
            (unsigned long long)given[rk_i].bits, (unsigned long long)given[rk_i].bits_hi);
   }'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("const log patched")