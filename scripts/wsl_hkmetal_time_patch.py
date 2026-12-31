#!/usr/bin/env python3
# b21: hk_nsb_path / hk_nsb_info log the duration and the resulting path of the original call
M = "/root/work/mtl_build/src/hkmetal.m"
s = open(M, "r", errors="replace").read()
if "NSB3 " in s:
    print("nsb3 already applied")
    raise SystemExit(0)

def replace_fn(src, sig, new):
    i = src.index(sig)
    j = src.index("\n}\n", i) + 3
    return src[:i] + new + src[j:]

new_info = '''hk_nsb_info(id self, SEL _cmd)
{
	static _Atomic int count;
	int k = atomic_fetch_add(&count, 1);
	uint64_t t0 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
	id r = ((id (*)(id, SEL))hk_nsb_info_orig)(self, _cmd);
	uint64_t t1 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);

	if (k < 40) {
		NSString *path = [(NSBundle *)self bundlePath];

		rw_print("NSB3 info #%d b=%s ms=%llu r=%s\\n", k,
			 path != nil ? [path UTF8String] : "(nil)", (unsigned long long)((t1 - t0) / 1000000),
			 r != nil ? "obj" : "nil");
	}
	return r;
}
'''
new_path = '''hk_nsb_path(id self, SEL _cmd, id name, id ext)
{
	static _Atomic int count;
	int k = atomic_fetch_add(&count, 1);
	uint64_t t0 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
	id r = ((id (*)(id, SEL, id, id))hk_nsb_path_orig)(self, _cmd, name, ext);
	uint64_t t1 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);

	if (k < 40) {
		NSString *path = [(NSBundle *)self bundlePath];

		rw_print("NSB3 path #%d b=%s name=%s ext=%s ms=%llu -> %s\\n", k,
			 path != nil ? [path UTF8String] : "(nil)",
			 name != nil ? [(NSString *)name UTF8String] : "(nil)",
			 ext != nil ? [(NSString *)ext UTF8String] : "(nil)",
			 (unsigned long long)((t1 - t0) / 1000000),
			 r != nil ? [(NSString *)r UTF8String] : "nil");
	}
	return r;
}
'''
s = replace_fn(s, "hk_nsb_info(id self, SEL _cmd)", new_info)
s = replace_fn(s, "hk_nsb_path(id self, SEL _cmd, id name, id ext)", new_path)
open(M, "w").write(s)
print("nsb3 applied")