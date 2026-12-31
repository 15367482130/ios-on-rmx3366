#!/usr/bin/env python3
# b17 sampler4: only absolute-path-looking argument strings are printed (s0..s2 must start with '/')
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "rk_pathok" in s:
    print("sampler4 already patched")
    raise SystemExit(0)
a = "   if (!(c0 == '/' || c0 == '.' || c0 == '_' || (c0 >= 'A' && c0 <= 'Z') || (c0 >= 'a' && c0 <= 'z')))\n      return 0;"
assert a in s
s = s.replace(a, "   if (c0 != '/')\n      return 0;", 1)
a2 = "         const int ha = rk_readstr(rk_x0, rk_a, sizeof(rk_a));\n         const int hb = rk_readstr(rk_x1, rk_b, sizeof(rk_b));\n         const int hc = rk_readstr(rk_x2, rk_c, sizeof(rk_c));"
assert a2 in s
b2 = "         int rk_pathok = 0;\n         const int ha = rk_readstr(rk_x0, rk_a, sizeof(rk_a));\n         const int hb = rk_readstr(rk_x1, rk_b, sizeof(rk_b));\n         const int hc = rk_readstr(rk_x2, rk_c, sizeof(rk_c));\n         if (ha || hb || hc) rk_pathok = 1;"
s = s.replace(a2, b2, 1)
open(M, "w").write(s)
print("sampler4 patched")