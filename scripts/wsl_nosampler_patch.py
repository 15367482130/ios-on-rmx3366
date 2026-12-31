#!/usr/bin/env python3
# b29: stop the in-process stack sampler in CollectionsPoster (it was eating CPU every 25 ms)
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_NO_SAMPLER" in s:
    print("already")
    raise SystemExit(0)
old = '''static void rk_sampler_start(void)
{
   static int started;
   if (started || !rk_on())
      return;'''
assert old in s
new = '''static void rk_sampler_start(void)
{
   static int started;
   return; /* HK_NO_SAMPLER */
   if (started || !rk_on())
      return;'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("sampler off")