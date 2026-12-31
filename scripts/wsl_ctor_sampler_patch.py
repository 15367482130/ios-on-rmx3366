#!/usr/bin/env python3
# b37: sample CP from dylib load (ctor) at 0.4 .. 2.9 s to see what takes 3 s before device_open
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_CTOR_SAMPLER" in s:
    print("already"); raise SystemExit(0)
anchor = '''   int pcr = pthread_create(&th, &a, rk_sampler_main, NULL);
   rwa_console("rkS: pthread_create rc=%d\\n", pcr);
   pthread_attr_destroy(&a);
}
'''
assert anchor in s
add = anchor + '''
static int hk_ctor_sample_ran; /* HK_CTOR_SAMPLER */
static void *hk_ctor_sampler_main(void *arg)
{
   (void)arg;
   struct timespec pre = {0, 400 * 1000 * 1000};
   nanosleep(&pre, NULL);
   rwa_console("rkS: ctor sample begin\\n");
   struct timespec ts = {0, 500 * 1000 * 1000};
   for (int i = 0; i < 6; i++) {
      rwa_console("rkS ctor tick=%llu\\n", (unsigned long long)rk_ms());
      rk_sampler_tick(0);
      nanosleep(&ts, NULL);
   }
   rwa_console("rkS: ctor sample end\\n");
   return NULL;
}
__attribute__((constructor)) static void hk_ctor_sampler(void)
{
   if (!rk_on())
      return;
   hk_ctor_sample_ran = 1;
   rwa_console("rkS: ctor start t=%llu\\n", (unsigned long long)rk_ms());
   pthread_t th;
   pthread_attr_t a;
   pthread_attr_init(&a);
   pthread_attr_setstacksize(&a, 512 * 1024);
   pthread_create(&th, &a, hk_ctor_sampler_main, NULL);
   pthread_attr_destroy(&a);
}
'''
s = s.replace(anchor, add, 1)
old = '''   static int started;
   if (started || !rk_on())
      return;'''
assert old in s
s = s.replace(old, '''   static int started;
   if (hk_ctor_sample_ran)
      return; /* HK_CTOR_SAMPLER: the ctor sampler covers the whole process */
   if (started || !rk_on())
      return;''', 1)
# need forward declaration of hk_ctor_sample_ran before rk_sampler_start
old2 = '''static int hk_ctor_sample_ran; /* HK_CTOR_SAMPLER */
static void *hk_ctor_sampler_main'''
s = s.replace(old2, '''static void *hk_ctor_sampler_main''', 1)
anchor2 = '''static void *rk_sampler_main(void *arg)'''
s = s.replace(anchor2, '''static int hk_ctor_sample_ran; /* HK_CTOR_SAMPLER */
static void *rk_sampler_main(void *arg)''', 1)
open(M, "w").write(s)
print("ctor sampler on")