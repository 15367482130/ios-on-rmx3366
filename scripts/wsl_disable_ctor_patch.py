#!/usr/bin/env python3
# Disable the b37/b38 constructor sampler (it spawned a thread in every process
# and suspended all threads for backtraces 6x, slowing shader compilation).
# Keep all RK logging and HK_DISP_TRACE instrumentation.
F = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(F, "r").read()
mark = "HK_CTOR_OFF"
if mark in s:
    print("already disabled")
else:
    old = "__attribute__((constructor)) static void hk_ctor_sampler(void)\n{\n"
    i = s.find(old)
    assert i >= 0, "ctor not found"
    j = s.find("if (!rk_on())", i)
    assert j >= 0 and j - i < 400, "unexpected ctor body"
    s = s[:i + len(old)] + "   return; /* HK_CTOR_OFF: sampler disabled for b39 */\n" + s[i + len(old):]
    open(F, "w").write(s)
    print("ctor sampler disabled")
