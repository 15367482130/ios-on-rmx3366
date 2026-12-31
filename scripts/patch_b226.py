p = '/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c'
s = open(p).read()
old = '''   const char *noseen = getenv("AIR_VK_NOSEEN");
   device->no_seen = noseen && !strcmp(noseen, "1");'''
new = '''   const char *noseen = getenv("AIR_VK_NOSEEN");
   device->no_seen = true;   /* test: do not force-map every imported surface; let seed/4ms decide the cache clean */'''
assert old in s
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('patched no_seen test')
