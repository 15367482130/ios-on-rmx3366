#!/usr/bin/env python3
# b21: RK() lines carry a monotonic millisecond stamp (rk@<ms>)
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "rk_ms(void)" in s:
    print("rk ts already patched")
    raise SystemExit(0)
old = '#define RK(...) do { if (rk_on()) rwa_console(__VA_ARGS__); } while (0)'
assert old in s
new = '''static uint64_t rk_ms(void)
{
   struct timespec ts;
   clock_gettime(CLOCK_UPTIME_RAW, &ts);
   return (uint64_t)ts.tv_sec * 1000 + (uint64_t)ts.tv_nsec / 1000000;
}
#define RK(...) do { if (rk_on()) { char rk_b_[600]; int rk_n_ = snprintf(rk_b_, sizeof(rk_b_), "rk@%llu ", (unsigned long long)rk_ms()); if (rk_n_ > 0 && rk_n_ < (int)sizeof(rk_b_)) snprintf(rk_b_ + rk_n_, sizeof(rk_b_) - (size_t)rk_n_, __VA_ARGS__); rwa_console("%s", rk_b_); } } while (0)'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("rk ts patched")