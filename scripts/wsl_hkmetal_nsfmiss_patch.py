#!/usr/bin/env python3
# b23: log the lookups that miss the stat fast path (before the slow original call)
M = "/root/work/mtl_build/src/hkmetal.m"
s = open(M, "r", errors="replace").read()
if "NSF miss" in s:
    print("nsf miss already applied")
    raise SystemExit(0)
old = '''	r = ((id (*)(id, SEL, id, id))hk_nsb_path_orig)(self, _cmd, name, ext);
	uint64_t t1 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);'''
new = '''	if (k < 60) {
		NSString *bp = [(NSBundle *)self bundlePath];

		rw_print("NSF miss #%d b=%s name=%s ext=%s\\n", k,
			 bp != nil ? [bp UTF8String] : "(nil)",
			 name != nil ? [(NSString *)name UTF8String] : "(nil)",
			 ext != nil ? [(NSString *)ext UTF8String] : "(nil)");
	}
	r = ((id (*)(id, SEL, id, id))hk_nsb_path_orig)(self, _cmd, name, ext);
	uint64_t t1 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);'''
assert old in s
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("nsf miss applied")