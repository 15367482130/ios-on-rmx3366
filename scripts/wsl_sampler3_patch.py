#!/usr/bin/env python3
# b15 sampler3: 25 ms ticks for 4 s, print only lines that carry an argument string (path), few others.
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "rk_path_lines" in s:
    print("sampler3 already patched")
    raise SystemExit(0)

a1 = "   struct timespec ts = {0, 250 * 1000 * 1000};\n   for (int tick = 0; tick < 48; tick++) {"
assert a1 in s
s = s.replace(a1, "   struct timespec ts = {0, 25 * 1000 * 1000};\n   for (int tick = 0; tick < 160; tick++) {", 1)

a2 = '''      at += (size_t)snprintf(line + at, sizeof(line) - at, " | x0=%#llx x2=%#llx", (unsigned long long)rk_x0, (unsigned long long)rk_x2);
      {
         char rk_s[140];
         if (rk_readstr(rk_x0, rk_s, sizeof(rk_s)))
            at += (size_t)snprintf(line + at, sizeof(line) - at, " s0='%.120s'", rk_s);
         if (rk_readstr(rk_x1, rk_s, sizeof(rk_s)))
            at += (size_t)snprintf(line + at, sizeof(line) - at, " s1='%.120s'", rk_s);
         if (rk_readstr(rk_x2, rk_s, sizeof(rk_s)))
            at += (size_t)snprintf(line + at, sizeof(line) - at, " s2='%.120s'", rk_s);
      }
      at += (size_t)snprintf(line + at, sizeof(line) - at, "\\n");
      rwa_console("%s", line);
'''
assert a2 in s
b2 = '''      {
         char rk_a[140] = "", rk_b[140] = "", rk_c[140] = "";
         const int ha = rk_readstr(rk_x0, rk_a, sizeof(rk_a));
         const int hb = rk_readstr(rk_x1, rk_b, sizeof(rk_b));
         const int hc = rk_readstr(rk_x2, rk_c, sizeof(rk_c));
         static int rk_path_lines, rk_plain_lines;
         if (ha || hb || hc) {
            if (rk_path_lines < 140) {
               rk_path_lines++;
               if (ha) at += (size_t)snprintf(line + at, sizeof(line) - at, " s0='%.110s'", rk_a);
               if (hb) at += (size_t)snprintf(line + at, sizeof(line) - at, " s1='%.110s'", rk_b);
               if (hc) at += (size_t)snprintf(line + at, sizeof(line) - at, " s2='%.110s'", rk_c);
               at += (size_t)snprintf(line + at, sizeof(line) - at, "\\n");
               rwa_console("%s", line);
            }
         } else if ((tick % 16) == 0 && rk_plain_lines < 40) {
            rk_plain_lines++;
            at += (size_t)snprintf(line + at, sizeof(line) - at, "\\n");
            rwa_console("%s", line);
         }
      }
'''
s = s.replace(a2, b2, 1)
open(M, "w").write(s)
print("sampler3 patched")