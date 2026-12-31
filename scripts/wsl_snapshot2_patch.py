#!/usr/bin/env python3
# b33: snapshots from 1.6 s to 4.1 s (after the work is done, before the 5 s kill), all threads, no line cap
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_SNAPSHOT2" in s:
    print("already"); raise SystemExit(0)
old = '''   struct timespec pre = {0, 600 * 1000 * 1000}; /* HK_EARLY_SAMPLER */
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 150 * 1000 * 1000};
   for (int tick = 0; tick < 12; tick++) {
      rwa_console("rkS tick %d\\n", tick);
      rk_sampler_tick(0);
      nanosleep(&ts, NULL);
   }'''
assert old in s
new = '''   struct timespec pre = {1, 600 * 1000 * 1000}; /* HK_SNAPSHOT2 */
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 250 * 1000 * 1000};
   for (int tick = 0; tick < 10; tick++) {
      rwa_console("rkS tick=%llu\\n", (unsigned long long)rk_ms());
      rk_sampler_tick(0);
      nanosleep(&ts, NULL);
   }'''
s = s.replace(old, new, 1)
old2 = "} else if ((tick % 16) == 0 && rk_plain_lines < 40) {"
assert old2 in s
s = s.replace(old2, "} else if ((tick % 16) == 0 && rk_plain_lines < 100000) { /* HK_SNAPSHOT2 */", 1)
open(M, "w").write(s)
print("snapshot2 on")