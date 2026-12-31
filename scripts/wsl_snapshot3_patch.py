#!/usr/bin/env python3
# b35: sparse snapshots at 3.0 s and 3.4 s only (so warm-cache CPs are caught while hung, low log volume)
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_SNAPSHOT3" in s:
    print("already"); raise SystemExit(0)
old = '''   struct timespec pre = {1, 600 * 1000 * 1000}; /* HK_SNAPSHOT2 */
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 250 * 1000 * 1000};
   for (int tick = 0; tick < 10; tick++) {
      rwa_console("rkS tick=%llu\\n", (unsigned long long)rk_ms());
      rk_sampler_tick(0);
      nanosleep(&ts, NULL);
   }'''
assert old in s
new = '''   struct timespec pre = {3, 0}; /* HK_SNAPSHOT3 */
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 400 * 1000 * 1000};
   for (int tick = 0; tick < 2; tick++) {
      rwa_console("rkS tick=%llu\\n", (unsigned long long)rk_ms());
      rk_sampler_tick(0);
      nanosleep(&ts, NULL);
   }'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("snapshot3 on")