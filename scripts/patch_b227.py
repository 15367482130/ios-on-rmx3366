p = '/root/work/instantnoodle-xnu/userland/src/hkmetal.m'
s = open(p).read()
old = '''#define HK_POOL_CLASSES 32
#define HK_POOL_EACH    128
#define HK_POOL_BYTES   (32u << 20)'''
new = '''#define HK_POOL_CLASSES 36
#define HK_POOL_EACH    128
#define HK_POOL_BYTES   (64u << 20)'''
assert old in s
s = s.replace(old, new, 1)

old = '''	if (length == 0 || length > (1u << 20)) {
		return -1;
	}
	if (length <= (64u << 10)) {
		*rounded = ((length - 1) / 4096 + 1) * 4096;
		return (int)((length - 1) / 4096);
	}
	*rounded = ((length - 1) / 65536 + 1) * 65536;
	return 16 + (int)((length - 1) / 65536);'''
new = '''	if (length == 0 || length > (16u << 20)) {
		return -1;
	}
	if (length <= (64u << 10)) {
		*rounded = ((length - 1) / 4096 + 1) * 4096;
		return (int)((length - 1) / 4096);
	}
	if (length <= (1u << 20)) {
		*rounded = ((length - 1) / 65536 + 1) * 65536;
		return 16 + (int)((length - 1) / 65536);
	}
	/* Large buffers of an app's open/close animation differ by a few bytes in length;
	 * round them to 4 MB classes so they are pooled and given back instead of allocated
	 * through gemNew (under gGPULock, 5-10 ms) again every frame. */
	*rounded = ((length - 1) / (4u << 20) + 1) * (4u << 20);
	return 32 + (int)((*rounded >> 22) - 1);'''
assert old in s
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('patched hkmetal pool')
