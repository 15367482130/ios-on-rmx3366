#!/usr/bin/env python3
# b19: NSBundle probe without any CF calls: use [(NSBundle *)self bundlePath] and UTF8String only.
M = "/root/work/mtl_build/src/hkmetal.m"
s = open(M, "r", errors="replace").read()
if "NSB2 " in s:
    print("nsb2 patch already applied")
    raise SystemExit(0)

def replace_fn(src, sig, new):
    i = src.index(sig)
    j = src.index("\n}\n", i) + 3
    return src[:i] + new + src[j:]

new_info = '''hk_nsb_info(id self, SEL _cmd)
{
	static _Atomic int count;
	int k = atomic_fetch_add(&count, 1);

	if (k < 40 || (k % 1000) == 0) {
		NSString *path = [(NSBundle *)self bundlePath];

		rw_print("NSB2 info #%d b=%s\\n", k, path != nil ? [path UTF8String] : "(nil)");
	}
	return ((id (*)(id, SEL))hk_nsb_info_orig)(self, _cmd);
}
'''
new_path = '''hk_nsb_path(id self, SEL _cmd, id name, id ext)
{
	static _Atomic int count;
	int k = atomic_fetch_add(&count, 1);

	if (k < 40 || (k % 1000) == 0) {
		NSString *path = [(NSBundle *)self bundlePath];

		rw_print("NSB2 path #%d b=%s name=%s ext=%s\\n", k,
			 path != nil ? [path UTF8String] : "(nil)",
			 name != nil ? [(NSString *)name UTF8String] : "(nil)",
			 ext != nil ? [(NSString *)ext UTF8String] : "(nil)");
	}
	return ((id (*)(id, SEL, id, id))hk_nsb_path_orig)(self, _cmd, name, ext);
}
'''
s = replace_fn(s, "hk_nsb_info(id self, SEL _cmd)", new_info)
s = replace_fn(s, "hk_nsb_path(id self, SEL _cmd, id name, id ext)", new_path)
open(M, "w").write(s)
print("nsb2 patch applied")