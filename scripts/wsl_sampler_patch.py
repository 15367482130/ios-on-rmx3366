#!/usr/bin/env python3
# b13: in-process thread sampler inside libvulkan_freedreno (air_vk.c)
# Starts when rk_on() (progname contains Poster/Collection) and samples all threads of this
# process every 250 ms for 12 s, writing "rkS ..." lines with dladdr-resolved frames to /dev/console.
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "rkS %d" in s:
    print("sampler already patched")
    raise SystemExit(0)

anchor = '#define RK(...) do { if (rk_on()) rwa_console(__VA_ARGS__); } while (0)'
assert anchor in s
code = r'''

#include <dlfcn.h>
#include <mach/mach.h>
#include <mach/arm/thread_status.h>
#include <mach/vm_map.h>
static void rk_sampler_tick(int tick)
{
   thread_act_array_t threads = NULL;
   mach_msg_type_number_t count = 0;
   if (task_threads(mach_task_self(), &threads, &count) != KERN_SUCCESS)
      return;
   for (mach_msg_type_number_t t = 0; t < count && t < 64; t++) {
      thread_basic_info_data_t info;
      mach_msg_type_number_t n = THREAD_BASIC_INFO_COUNT;
      arm_thread_state64_t state;
      mach_msg_type_number_t m = ARM_THREAD_STATE64_COUNT;
      if (threads[t] == mach_thread_self())
         continue;
      if (thread_info(threads[t], THREAD_BASIC_INFO, (thread_info_t)&info, &n) != KERN_SUCCESS)
         continue;
      const bool running = info.run_state == TH_STATE_RUNNING && !(info.flags & TH_FLAGS_IDLE);
      if (!running && (tick & 3) != 0)
         continue;
      if (thread_suspend(threads[t]) != KERN_SUCCESS)
         continue;
      if (thread_get_state(threads[t], ARM_THREAD_STATE64, (thread_state_t)&state, &m) != KERN_SUCCESS) {
         thread_resume(threads[t]);
         continue;
      }
      uint64_t pc = __darwin_arm_thread_state64_get_pc(state) & 0x0000000fffffffffull;
      uint64_t fp = __darwin_arm_thread_state64_get_fp(state);
      uint64_t pcs[20];
      unsigned depth = 0;
      for (; depth < 20; depth++) {
         uint64_t frame[2];
         vm_size_t got = 0;
         pcs[depth] = pc;
         if (fp == 0 || (fp & 7) != 0 || fp < 0x100000000ull ||
             vm_read_overwrite(mach_task_self(), fp, sizeof(frame), (vm_address_t)frame, &got) != KERN_SUCCESS ||
             got != sizeof(frame)) {
            depth++;
            break;
         }
         pc = frame[1] & 0x0000000fffffffffull;
         fp = frame[0];
      }
      thread_resume(threads[t]);
      char line[1100];
      size_t at = 0;
      at += (size_t)snprintf(line + at, sizeof(line) - at, "rkS %d %#x %c %d%% cpu=%ums:",
                             tick, (unsigned)threads[t], running ? 'R' : 'W', info.cpu_usage / 10,
                             (unsigned)(info.user_time.seconds * 1000 + info.user_time.microseconds / 1000 +
                                        info.system_time.seconds * 1000 + info.system_time.microseconds / 1000));
      for (unsigned i = 0; i < depth && at + 90 < sizeof(line); i++) {
         Dl_info where;
         if (dladdr((const void *)pcs[i], &where) && where.dli_fname != NULL) {
            const char *leaf = strrchr(where.dli_fname, '/');
            const char *base = leaf != NULL ? leaf + 1 : where.dli_fname;
            if (where.dli_sname != NULL && strcmp(where.dli_sname, "<redacted>") != 0)
               at += (size_t)snprintf(line + at, sizeof(line) - at, " %.18s:%.34s", base, where.dli_sname);
            else
               at += (size_t)snprintf(line + at, sizeof(line) - at, " %.18s+%#llx", base,
                                      (unsigned long long)(pcs[i] - (uint64_t)where.dli_fbase));
         } else {
            at += (size_t)snprintf(line + at, sizeof(line) - at, " %#llx", (unsigned long long)pcs[i]);
         }
      }
      at += (size_t)snprintf(line + at, sizeof(line) - at, "\n");
      rwa_console("%s", line);
   }
   for (mach_msg_type_number_t t = 0; t < count && t < 64; t++)
      mach_port_deallocate(mach_task_self(), threads[t]);
   vm_deallocate(mach_task_self(), (vm_address_t)threads, count * sizeof(*threads));
}
static void *rk_sampler_main(void *arg)
{
   (void)arg;
   struct timespec ts = {0, 250 * 1000 * 1000};
   for (int tick = 0; tick < 48; tick++) {
      rk_sampler_tick(tick);
      nanosleep(&ts, NULL);
   }
   return NULL;
}
static void rk_sampler_start(void)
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
}
'''
s = s.replace(anchor, anchor + code, 1)

anchor2 = '''   pthread_mutex_lock(&open_lock);
   device->open_next = open_devices;'''
assert anchor2 in s
s = s.replace(anchor2, '''   rk_sampler_start();
   pthread_mutex_lock(&open_lock);
   device->open_next = open_devices;''', 1)
open(M, "w").write(s)
print("sampler patched")