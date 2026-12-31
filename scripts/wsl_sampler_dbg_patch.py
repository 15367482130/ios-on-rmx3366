#!/usr/bin/env python3
# b31: find out whether the delayed sampler thread really starts (print at start + thread entry)
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_SAMPLER_DBG" in s:
    print("already"); raise SystemExit(0)
old = '''static void rk_sampler_start(void)
{
   static int started;
   if (started || !rk_on())
      return;
   started = 1;
   pthread_t th;
   pthread_attr_t a;
   pthread_attr_init(&a);
   pthread_attr_setstacksize(&a, 512 * 1024);
   pthread_create(&th, &a, rk_sampler_main, NULL);
   pthread_attr_destroy(&a);
}'''
assert old in s, "start fn not found"
new = '''static void rk_sampler_start(void)
{
   static int started;
   if (started || !rk_on())
      return;
   started = 1;
   rwa_console("rkS: sampler_start called\\n"); /* HK_SAMPLER_DBG */
   pthread_t th;
   pthread_attr_t a;
   pthread_attr_init(&a);
   pthread_attr_setstacksize(&a, 512 * 1024);
   int pcr = pthread_create(&th, &a, rk_sampler_main, NULL);
   rwa_console("rkS: pthread_create rc=%d\\n", pcr);
   pthread_attr_destroy(&a);
}'''
s = s.replace(old, new, 1)
old2 = '''   (void)arg;
   /* HK_LATE_SAMPLER */
   struct timespec pre = {3, 0};'''
assert old2 in s
new2 = '''   (void)arg;
   rwa_console("rkS: thread entered\\n"); /* HK_SAMPLER_DBG */
   /* HK_LATE_SAMPLER */
   struct timespec pre = {3, 0};'''
s = s.replace(old2, new2, 1)
open(M, "w").write(s)
print("sampler dbg on")