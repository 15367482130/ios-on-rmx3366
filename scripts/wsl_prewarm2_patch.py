#!/usr/bin/env python3
# b28: print which processes reach rwa_device_open; prewarm from any long-lived one
# (not CollectionsPoster and not the crash-looping mediaserverd)
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_PREWARM2" in s:
    print("already")
    raise SystemExit(0)
old = '''   if (once || !n || strcmp(n, "SpringBoard") != 0)
      return;
   once = 1;'''
assert old in s
new = '''   if (once)
      return;
   hk_prewarm_say("prewarm: devopen prog=%s\\n", n ? n : "(nil)");
   if (!n || strstr(n, "Poster") || strstr(n, "Collection") || strstr(n, "mediaserverd"))
      return;
   once = 1; /* HK_PREWARM2 */'''
s = s.replace(old, new, 1)
open(M, "w").write(s)
print("kick patched")