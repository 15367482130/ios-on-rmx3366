# -*- coding: utf-8 -*-
# 按用户确认（“全部清理吧”）删除 A-E 五组候选；保留 KEEP 名单与目录结构。
import os, re, json, sys

ROOT = r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21'
GB = 1024 ** 3
KEEP = {'itn-final-epoch.bin', 'itn-final-persist.bin', 'itn-varfixed2.bin',
        'loader-ufs15.img', 'rd_fixed.apfs', 'rd_wifi.apfs'}

groups = [
    ('A', lambda rel: bool(re.match(r'^work\\itn-metal-b\d+.*\.bin$', rel))),
    ('B', lambda rel: bool(re.match(r'^work\\system_metal.*\.apfs$', rel))),
    ('C', lambda rel: bool(re.match(r'^work\\itn-.*\.bin$', rel)) and not re.match(r'^work\\itn-metal-b\d+', rel)),
    ('D', lambda rel: rel.startswith(('work\\gocache\\', 'work\\zigtool\\', 'work\\go-win\\'))
         or bool(re.search(r'\.(zip|tar\.xz|tar\.gz|tgz)$', rel))),
    ('E', lambda rel: rel.startswith('work\\') and rel.endswith('.apfs')
         and not re.match(r'^work\\system_metal.*\.apfs$', rel)),
]

files = []
for base, dn, fn in os.walk(ROOT):
    for f in fn:
        p = os.path.join(base, f)
        try:
            st = os.stat(p)
        except OSError:
            continue
        files.append((p, os.path.relpath(p, ROOT), st.st_size))

used = set()
plan = {}
for g, pred in groups:
    sel = [x for x in files if pred(x[1]) and os.path.basename(x[1]) not in KEEP and x[1] not in used]
    plan[g] = sel
    used.update(x[1] for x in sel)

total_files = sum(len(v) for v in plan.values())
total_bytes = sum(x[2] for v in plan.values() for x in v)

if '--apply' not in sys.argv:
    for g, _ in groups:
        print('%s: %d files, %.2f GB' % (g, len(plan[g]), sum(x[2] for x in plan[g]) / GB), flush=True)
    print('TOTAL: %d files, %.2f GB' % (total_files, total_bytes / GB), flush=True)
    json.dump([x[0] for v in plan.values() for x in v],
              open(os.path.join(ROOT, 'work', '_cleanup_plan.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    sys.exit(0)

freed = 0
errs = 0
for g, _ in groups:
    gb = 0
    for p, rel, sz in plan[g]:
        ok = False
        for attempt in range(2):
            try:
                os.remove(p)
                ok = True
                break
            except PermissionError:
                # Go 模块缓存文件带只读属性，先去掉只读再删
                try:
                    os.chmod(p, 0o666)
                except OSError:
                    pass
            except OSError:
                break
        if ok:
            freed += sz
            gb += sz
        else:
            errs += 1
            if errs <= 5:
                print('ERR', rel, flush=True)
    print('deleted group %s: %d files, %.2f GB' % (g, len(plan[g]), gb / GB), flush=True)

# 清空 D 组留下的空目录（自底向上，仅限这几个缓存目录）
for sub in ('gocache', 'zigtool', 'go-win'):
    root = os.path.join(ROOT, 'work', sub)
    if not os.path.isdir(root):
        continue
    for base, dn, fn in os.walk(root, topdown=False):
        try:
            os.rmdir(base)
        except OSError:
            pass
print('FREED %.2f GB, errors %d' % (freed / GB, errs), flush=True)
