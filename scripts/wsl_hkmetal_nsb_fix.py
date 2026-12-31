#!/usr/bin/env python3
# b18: fix hk_nsb_url: no CFCopyDescription (crashed with SIGTRAP inside CoreFoundation);
# use CFURLGetFileSystemRepresentation instead. Also cap lines at 60 and add ticks.
M = "/root/work/mtl_build/src/hkmetal.m"
s = open(M, "r", errors="replace").read()
if "CFURLGetFileSystemRepresentation" in s:
    print("nsb fix already applied")
    raise SystemExit(0)
start = s.index("hk_nsb_url(void *b, char *out, size_t cap)")
end = s.index("\n}\n", start) + 3
new = '''hk_nsb_url(void *b, char *out, size_t cap)
{
	CFURLRef u = b != NULL ? CFBundleCopyBundleURL((CFBundleRef)b) : NULL;

	snprintf(out, cap, "?");
	if (u != NULL) {
		if (!CFURLGetFileSystemRepresentation(u, true, (UInt8 *)out, (CFIndex)cap))
			snprintf(out, cap, "?");
		CFRelease(u);
	}
}
'''
s = s[:start] + new + s[end:]
open(M, "w").write(s)
print("nsb fix applied")