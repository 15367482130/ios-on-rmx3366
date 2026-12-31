import io, sys

P = '/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_to_nir.c'
s = open(P).read()
orig = s

if 'AIRDBG' in s:
    print('already patched')
    sys.exit(0)


def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)

rep('#include <stdio.h>\n', '#include <stdio.h>\n#include <errno.h>\n#include <time.h>\n')

rep("""         if (mkdir(dir, 0777) == 0)
            chmod(dir, 01777);""",
"""         int ap_mr = mkdir(dir, 0777), ap_me = errno;
         if (ap_mr == 0)
            chmod(dir, 01777);
         fprintf(stderr, "AIRDBG: cache dir %s mkdir=%d errno=%d\\n", dir, ap_mr, ap_me);""")

rep("""   int fd = open(temporary, O_WRONLY | O_CREAT | O_EXCL, 0644);
   if (fd < 0)
      return;
   const bool whole = write(fd, bytes, size) == (ssize_t)size;
   close(fd);
   if (!whole || rename(temporary, path) != 0)
      unlink(temporary);""",
"""   int fd = open(temporary, O_WRONLY | O_CREAT | O_EXCL, 0644);
   if (fd < 0) {
      fprintf(stderr, "AIRDBG: cache write open %s failed errno=%d\\n", temporary, errno);
      return;
   }
   const bool whole = write(fd, bytes, size) == (ssize_t)size;
   close(fd);
   if (!whole || rename(temporary, path) != 0) {
      fprintf(stderr, "AIRDBG: cache write failed %s whole=%d errno=%d\\n", temporary, (int)whole, errno);
      unlink(temporary);
   } else {
      fprintf(stderr, "AIRDBG: cache wrote %zu bytes %s\\n", size, path);
   }""")

rep("""                       air_cache_path(key, "", path, sizeof(path));
   if (cached) {
      nir_shader *found = air_cache_load(mem_ctx, path, nir_options, info);
      if (found)
         return found;
   }
""",
"""                       air_cache_path(key, "", path, sizeof(path));
   if (cached) {
      nir_shader *found = air_cache_load(mem_ctx, path, nir_options, info);
      fprintf(stderr, "AIRDBG: air_to_nir entry=%s size=%zu hit=%d\\n", entry_point ? entry_point : "?", size, found != NULL);
      if (found)
         return found;
   } else {
      fprintf(stderr, "AIRDBG: air_to_nir entry=%s size=%zu NOKEY\\n", entry_point ? entry_point : "?", size);
   }
   struct timespec ap_t0, ap_t1;
   clock_gettime(CLOCK_MONOTONIC, &ap_t0);
""")

rep("""   ralloc_free(table);
   if (cached && nir) {
      memcpy(info->cache_key, key, sizeof(key));
      air_cache_store(path, nir, info);
   }
   return nir;
}""",
"""   ralloc_free(table);
   if (cached && nir) {
      memcpy(info->cache_key, key, sizeof(key));
      air_cache_store(path, nir, info);
   }
   clock_gettime(CLOCK_MONOTONIC, &ap_t1);
   fprintf(stderr, "AIRDBG: translated entry=%s in %ld ms ok=%d\\n", entry_point ? entry_point : "?",
           (long)((ap_t1.tv_sec - ap_t0.tv_sec) * 1000 + (ap_t1.tv_nsec - ap_t0.tv_nsec) / 1000000), nir != NULL);
   return nir;
}""")

open(P, 'w').write(s)
print('patched', len(orig), '->', len(s))