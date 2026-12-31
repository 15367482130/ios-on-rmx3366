p = "/tmp/cellbuild.py"
s = open(p).read()
old = '''for p in list(repodev.glob("*.c"))+list(repodev.glob("*.h")):
    shutil.copyfile(p, stdev/p.name)'''
new = '''for p in list(repodev.glob("*.c"))+list(repodev.glob("*.h")):
    if p.name in ("hk_ufs.c","hk_ufshc.c","hk_ufshc.h"):
        shutil.copyfile(p, stdev/p.name)
    elif not (stdev/p.name).exists():
        shutil.copyfile(p, stdev/p.name)'''
assert old in s
s = s.replace(old, new)
open(p, "w").write(s)
print("ok")
