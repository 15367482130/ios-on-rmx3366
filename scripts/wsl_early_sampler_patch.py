#!/usr/bin/env python3
# b32: earlier and more frequent delayed snapshots (0.6 s .. 2.4 s) to catch CP either in its work or in exit
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_EARLY_SAMPLER" in s:
    print("already"); raise SystemExit(0)
old = '''   struct timespec pre = {3, 0};
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 200 * 1000 * 1000};
   for (int tick = 0; tick < 8; tick++) {
      rk_sampler_tick(0);
      nanosleep(&ts, NULL);
   }
   rwa_console("rkS: late snapshot end\\n");'''
assert old in s, "late block not found"
new = '''   struct timespec pre = {0, 600 * 1000 * 1000}; /* HK_EARLY_SAMPLER */
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 150 * 1000 * 1000};
   for (int tick = 0; tick < 12; tick++) {
      rwa_console("rkS tick %d\\n", tick);
      rk_sampler_tick(0);
      nanosleep(&ts, NULL);
   }
   rwa_console("rkS: late snapshot end\\n");'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("early sampler on")