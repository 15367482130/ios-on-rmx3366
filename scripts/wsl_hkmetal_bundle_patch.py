#!/usr/bin/env python3
# b15 HKMetal: interpose CFBundleGetInfoDictionary to log which bundle is being looked up (rate-limited)
M = "/root/work/mtl_build/src/hkmetal.m"
s = open(M, "r", errors="replace").read()
if "hk_cfgi_logged" in s:
    print("hkmetal bundle patch already applied")
    raise SystemExit(0)
anchor = "static void hk_serve_function_constants(void);   /* M5c: FUNCTION CONSTANTS, below */"
assert anchor in s
code = r'''
/* b15 (diagnosis): who asks CFBundleGetInfoDictionary, and about which bundle */
typedef CFDictionaryRef (*hk_cfgi_fn)(CFBundleRef);
static CFDictionaryRef hk_cfgi_logged(CFBundleRef b);

static CFDictionaryRef
hk_cfgi_logged(CFBundleRef b)
{
	static hk_cfgi_fn orig;

	if (orig == NULL) {
		orig = (hk_cfgi_fn)dlsym(RTLD_NEXT, "CFBundleGetInfoDictionary");
	}
	{
		static int lines;
		const char *n = getprogname();

		if (lines < 120 && n != NULL && (strstr(n, "Poster") || strstr(n, "Collection"))) {
			char text[256] = "?";
			CFURLRef u = b != NULL ? CFBundleCopyBundleURL(b) : NULL;

			lines++;
			if (u != NULL) {
				CFStringRef d = CFCopyDescription(u);

				if (d != NULL) {
					if (!CFStringGetCString(d, text, sizeof(text), kCFStringEncodingUTF8)) {
						snprintf(text, sizeof(text), "?");
					}
					CFRelease(d);
				}
				CFRelease(u);
			}
			rw_print("bundle lookup #%d: %s\n", lines, text);
		}
	}
	return orig != NULL ? orig(b) : NULL;
}

__attribute__((used)) static struct {
	const void *replacement;
	const void *replacee;
} hk_interpose_cfgi __attribute__((section("__DATA,__interpose"))) = {
	(const void *)(unsigned long)&hk_cfgi_logged,
	(const void *)(unsigned long)&CFBundleGetInfoDictionary,
};

'''
s = s.replace(anchor, code + anchor, 1)
open(M, "w").write(s)
print("hkmetal bundle patch applied")