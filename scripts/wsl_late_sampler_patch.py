#!/usr/bin/env python3
# b30: sampler off for the first 3 s (so it cannot slow the startup), then take 6 all-thread snapshots
# 200 ms apart to see where CollectionsPoster is stuck after its work is done.
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_LATE_SAMPLER" in s:
    print("already"); raise SystemExit(0)
assert "   return; /* HK_NO_SAMPLER */\n" in s
s = s.replace("   return; /* HK_NO_SAMPLER */\n", "", 1)
old = '''static void *rk_sampler_main(void *arg)
{
   (void)arg;
   struct timespec ts = {0, 25 * 1000 * 1000};
   for (int tick = 0; tick < 160; tick++) {
      rk_sampler_tick(tick);
      nanosleep(&ts, NULL);
   }
   return NULL;
}'''
assert old in s
new = '''static void *rk_sampler_main(void *arg)
{
   (void)arg;
   /* HK_LATE_SAMPLER */
   struct timespec pre = {3, 0};
   nanosleep(&pre, NULL);
   rwa_console("rkS: late snapshot begin\\n");
   struct timespec ts = {0, 200 * 1000 * 1000};
   for (int tick = 0; tick < 8; tick++) {
      rk_sampler_tick(0);
      nanosleep(&ts, NULL);
   }
   rwa_console("rkS: late snapshot end\\n");
   return NULL;
}'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("late sampler on")