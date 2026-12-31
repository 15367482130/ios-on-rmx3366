#!/usr/bin/env python3
# b14: sampler also prints x0/x1 argument strings (paths) seen when the leaf is in open/stat/opendir etc.
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "rk_readstr" in s:
    print("sampler2 already patched")
    raise SystemExit(0)

anchor = "static void rk_sampler_tick(int tick)\n"
assert anchor in s
helper = r'''static int rk_readstr(uint64_t addr, char *out, size_t cap)
{
   if (addr < 0x100000000ull || cap < 4)
      return 0;
   char buf[160];
   vm_size_t got = 0;
   if (vm_read_overwrite(mach_task_self(), (vm_address_t)addr, sizeof(buf) - 1, (vm_address_t)buf, &got) != KERN_SUCCESS ||
       got < 2)
      return 0;
   buf[got] = 0;
   const char c0 = buf[0];
   if (!(c0 == '/' || c0 == '.' || c0 == '_' || (c0 >= 'A' && c0 <= 'Z') || (c0 >= 'a' && c0 <= 'z')))
      return 0;
   size_t n = 0;
   for (; n < got && buf[n] != 0 && n + 1 < cap; n++) {
      const unsigned char c = (unsigned char)buf[n];
      if (c < 0x20 || c > 0x7e)
         return 0;
   }
   if (n < 2)
      return 0;
   memcpy(out, buf, n);
   out[n] = 0;
   return 1;
}
'''
s = s.replace(anchor, helper + anchor, 1)

anchor2 = "      thread_resume(threads[t]);\n      char line[1100];\n"
assert anchor2 in s
s = s.replace(anchor2, "      const uint64_t rk_x0 = state.__x[0], rk_x1 = state.__x[1], rk_x2 = state.__x[2], rk_x3 = state.__x[3];\n"
                        "      thread_resume(threads[t]);\n      char line[1500];\n", 1)

anchor3 = "      at += (size_t)snprintf(line + at, sizeof(line) - at, \"\\n\");\n      rwa_console(\"%s\", line);\n"
assert anchor3 in s
add = r'''      at += (size_t)snprintf(line + at, sizeof(line) - at, " | x0=%#llx x2=%#llx", (unsigned long long)rk_x0, (unsigned long long)rk_x2);
      {
         char rk_s[140];
         if (rk_readstr(rk_x0, rk_s, sizeof(rk_s)))
            at += (size_t)snprintf(line + at, sizeof(line) - at, " s0='%.120s'", rk_s);
         if (rk_readstr(rk_x1, rk_s, sizeof(rk_s)))
            at += (size_t)snprintf(line + at, sizeof(line) - at, " s1='%.120s'", rk_s);
         if (rk_readstr(rk_x2, rk_s, sizeof(rk_s)))
            at += (size_t)snprintf(line + at, sizeof(line) - at, " s2='%.120s'", rk_s);
      }
      at += (size_t)snprintf(line + at, sizeof(line) - at, "\n");
      rwa_console("%s", line);
'''
s = s.replace(anchor3, add, 1)
open(M, "w").write(s)
print("sampler2 patched")