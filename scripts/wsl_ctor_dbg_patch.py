#!/usr/bin/env python3
# b38: print unconditionally at ctor to see when the library is loaded and what getprogname says
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_CTOR_DBG" in s:
    print("already"); raise SystemExit(0)
old = '''__attribute__((constructor)) static void hk_ctor_sampler(void)
{
   if (!rk_on())
      return;'''
assert old in s
new = '''__attribute__((constructor)) static void hk_ctor_sampler(void)
{
   rwa_console("rkS: ctor fired prog=%s t=%llu\\n", getprogname() ? getprogname() : "(nil)", (unsigned long long)rk_ms()); /* HK_CTOR_DBG */
   if (!rk_on())
      return;'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("ctor dbg on")