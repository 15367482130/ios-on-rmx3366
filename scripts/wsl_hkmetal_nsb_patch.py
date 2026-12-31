#!/usr/bin/env python3
# b16: swizzle -[NSBundle infoDictionary] and -[NSBundle pathForResource:ofType:] to log which
# bundle/resource is asked (Poster processes only, rate-limited).
M = "/root/work/mtl_build/src/hkmetal.m"
s = open(M, "r", errors="replace").read()
if "hk_nsb_probe" in s:
    print("nsb patch already applied")
    raise SystemExit(0)

anchor = "static void\nhk_say_traps(void)\n{\n"
assert anchor in s
code = r'''
/* b16: what the system asks NSBundle for, and which bundle it asks (CollectionsPoster only) */
static IMP hk_nsb_info_orig;
static IMP hk_nsb_path_orig;

static void
hk_nsb_url(void *b, char *out, size_t cap)
{
	CFURLRef u = b != NULL ? CFBundleCopyBundleURL((CFBundleRef)b) : NULL;

	snprintf(out, cap, "?");
	if (u != NULL) {
		CFStringRef d = CFCopyDescription(u);

		if (d != NULL) {
			if (!CFStringGetCString(d, out, (CFIndex)cap, kCFStringEncodingUTF8))
				snprintf(out, cap, "?");
			CFRelease(d);
		}
		CFRelease(u);
	}
}

static id
hk_nsb_info(id self, SEL _cmd)
{
	static _Atomic int count;
	int k = atomic_fetch_add(&count, 1);

	if (k < 100) {
		char url[200];

		hk_nsb_url((__bridge void *)self, url, sizeof(url));
		rw_print("NSB info #%d %s\n", k, url);
	}
	return ((id (*)(id, SEL))hk_nsb_info_orig)(self, _cmd);
}

static id
hk_nsb_path(id self, SEL _cmd, id name, id ext)
{
	static _Atomic int count;
	int k = atomic_fetch_add(&count, 1);

	if (k < 100) {
		char url[200];

		hk_nsb_url((__bridge void *)self, url, sizeof(url));
		rw_print("NSB path #%d %s name=%s ext=%s\n", k, url,
			 name != nil ? [(NSString *)name UTF8String] : "(nil)",
			 ext != nil ? [(NSString *)ext UTF8String] : "(nil)");
	}
	return ((id (*)(id, SEL, id, id))hk_nsb_path_orig)(self, _cmd, name, ext);
}

static void
hk_nsb_probe(void)
{
	static int done;
	const char *n;
	Class cls;

	if (done)
		return;
	done = 1;
	n = getprogname();
	if (n == NULL || !(strstr(n, "Poster") || strstr(n, "Collection")))
		return;
	cls = objc_getClass("NSBundle");
	if (cls == NULL)
		return;
	{
		Method m = class_getInstanceMethod(cls, @selector(infoDictionary));
		Method p = class_getInstanceMethod(cls, @selector(pathForResource:ofType:));

		if (m != NULL)
			hk_nsb_info_orig = method_setImplementation(m, (IMP)hk_nsb_info);
		if (p != NULL)
			hk_nsb_path_orig = method_setImplementation(p, (IMP)hk_nsb_path);
		rw_print("NSB probe installed info=%d path=%d\n", m != NULL, p != NULL);
	}
}

'''
s = s.replace(anchor, code + anchor, 1)

anchor2 = "\tsigaction(SIGTRAP, &action, NULL);\n\thk_sample_on_notice();\n"
assert anchor2 in s
s = s.replace(anchor2, anchor2 + "\thk_nsb_probe();\n", 1)
open(M, "w").write(s)
print("nsb patch applied")