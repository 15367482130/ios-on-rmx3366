#!/usr/bin/env python3
# b36: device_open happens ~3.0 s after CP spawn, so sample from device_open+0.5 s .. +2.0 s
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_SNAPSHOT4" in s:
    print("already"); raise SystemExit(0)
old = '''   struct timespec pre = {3, 0}; /* HK_SNAPSHOT3 */
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 400 * 1000 * 1000};
   for (int tick = 0; tick < 2; tick++) {'''
assert old in s
new = '''   struct timespec pre = {0, 500 * 1000 * 1000}; /* HK_SNAPSHOT4 */
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 250 * 1000 * 1000};
   for (int tick = 0; tick < 6; tick++) {'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("snapshot4 on")