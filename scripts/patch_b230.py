import subprocess, pathlib, sys
repo = pathlib.Path('/root/work/instantnoodle-xnu/userland/src')
out = pathlib.Path('/root/work')
s = (repo / 'hkmetal.m').read_text().replace('/hackios', '/redwood')
# make sure pool extension survived (canonical source was patched by patch_b227.py)
assert 'HK_POOL_CLASSES 36' in s and 'length > (16u << 20)' in s, 'pool patch missing'
# add pthread include
if '#include <pthread.h>' not in s:
    idx = s.find('#include <mach/mach_time.h>')
    if idx < 0:
        idx = s.find('#import <Foundation/Foundation.h>')
    assert idx >= 0
    s = s[:idx] + '#include <pthread.h>\n' + s[idx:]
worker = r'''
/* Four threads over the rows of a 420 surface's copy: each row reads its own two chroma rows
 * and writes its own RGBA row, so the picture is the same and a 23 ms copy of a large surface
 * on the main thread (a missed refresh or two) is a quarter of it. */
struct hk_420_rows_job {
	const uint8_t *y, *uv;
	size_t ys, uvs;
	NSUInteger w, h, ch, start, end;
	bool video;
	uint8_t *rgba;
};

static void *
hk_420_rows_worker(void *arg)
{
	struct hk_420_rows_job *j = (struct hk_420_rows_job *)arg;

	for (NSUInteger r = j->start; r < j->end; r++) {
		const NSUInteger c0 = r / 2;
		const NSUInteger c1 = (r & 1) ? MIN(c0 + 1, j->ch - 1) : (c0 > 0 ? c0 - 1 : 0);

		hk_420_line(j->y + r * j->ys, j->uv + c0 * j->uvs, j->uv + c1 * j->uvs, j->w, j->video,
			    j->rgba + r * j->w * 4);
	}
	return NULL;
}

'''
marker = 'static void\nhk_420_line('
assert marker in s
# insert worker after hk_420_line function end (before the next comment block starting /*\n * A 420 SURFACE'S COPY)
idx = s.find('/*\n * A 420 SURFACE\'S COPY, KEPT')
assert idx > 0
s = s[:idx] + worker + s[idx:]
old_loop = '''	for (NSUInteger j = 0; !raw && !floats && j < h; j++) {
		const NSUInteger c0 = j / 2;
		const NSUInteger c1 = (j & 1) ? MIN(c0 + 1, ch - 1) : (c0 > 0 ? c0 - 1 : 0);

		hk_420_line(y + j * ys, uv + c0 * uvs, uv + c1 * uvs, w, video, rgba + j * w * 4);
	}'''
new_loop = '''	if (!raw && !floats && h >= 64) {
		enum { HK_420_THREADS = 4 };
		pthread_t threads[HK_420_THREADS];
		struct hk_420_rows_job jobs[HK_420_THREADS];
		int made_threads = 0;

		for (int t = 0; t < HK_420_THREADS; t++) {
			jobs[t].y = y; jobs[t].uv = uv; jobs[t].ys = ys; jobs[t].uvs = uvs;
			jobs[t].w = w; jobs[t].h = h; jobs[t].ch = ch; jobs[t].video = video; jobs[t].rgba = rgba;
			jobs[t].start = (NSUInteger)((uint64_t)h * t / HK_420_THREADS);
			jobs[t].end = (NSUInteger)((uint64_t)h * (t + 1) / HK_420_THREADS);
		}
		/* The caller's thread does the first quarter; three workers do the rest. */
		for (int t = 1; t < HK_420_THREADS; t++) {
			if (pthread_create(&threads[t], NULL, hk_420_rows_worker, &jobs[t]) == 0) {
				made_threads = t;
			} else {
				hk_420_rows_worker(&jobs[t]);
			}
		}
		hk_420_rows_worker(&jobs[0]);
		for (int t = 1; t <= made_threads; t++) {
			pthread_join(threads[t], NULL);
		}
	} else {
		for (NSUInteger j = 0; !raw && !floats && j < h; j++) {
			const NSUInteger c0 = j / 2;
			const NSUInteger c1 = (j & 1) ? MIN(c0 + 1, ch - 1) : (c0 > 0 ? c0 - 1 : 0);

			hk_420_line(y + j * ys, uv + c0 * uvs, uv + c1 * uvs, w, video, rgba + j * w * 4);
		}
	}'''
assert old_loop in s
s = s.replace(old_loop, new_loop, 1)
(out / 'hkmetal.b230.m').write_text(s)
d = (repo / 'hkdrawable.m').read_text().replace('/hackios', '/redwood')
(out / 'hkdrawable.b230.m').write_text(d)
print('wrote b230 sources')
