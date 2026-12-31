#!/usr/bin/env python3
# b22: NSBundle pathForResource fast path -- CFBundleCopyResourceURL on hackiOS burns
# ~1.5 s CPU per call (ICU locale / Info.plist scan). Check bundlePath/name.ext directly.
M = "/root/work/mtl_build/src/hkmetal.m"
s = open(M, "r", errors="replace").read()
if "NSF hit" in s:
    print("nsf already applied")
    raise SystemExit(0)

old = '''hk_nsb_path(id self, SEL _cmd, id name, id ext)
{
	static _Atomic int count;
	int k = atomic_fetch_add(&count, 1);
	uint64_t t0 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
	id r = ((id (*)(id, SEL, id, id))hk_nsb_path_orig)(self, _cmd, name, ext);
	uint64_t t1 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
'''
new = '''hk_nsb_path(id self, SEL _cmd, id name, id ext)
{
	static _Atomic int count;
	int k = atomic_fetch_add(&count, 1);
	uint64_t t0 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
	id r;

	if (name != NULL && [name isKindOfClass:[NSString class]]) {
		NSString *bp = [(NSBundle *)self bundlePath];

		if (bp != nil) {
			NSString *cand = ext != nil
			    ? [bp stringByAppendingPathComponent:[NSString stringWithFormat:@"%@.%@", name, ext]]
			    : [bp stringByAppendingPathComponent:(NSString *)name];
			struct stat nst;

			if (cand != nil && stat([cand fileSystemRepresentation], &nst) == 0 && S_ISREG(nst.st_mode)) {
				if (k < 40)
					rw_print("NSF hit #%d %s\\n", k, [cand UTF8String]);
				return cand;
			}
		}
	}
	r = ((id (*)(id, SEL, id, id))hk_nsb_path_orig)(self, _cmd, name, ext);
	uint64_t t1 = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
'''
assert old in s
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("nsf applied")