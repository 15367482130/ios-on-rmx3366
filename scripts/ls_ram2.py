import sys, re, time
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

def ls(path, pat):
    t0 = time.time()
    c = A.Container(path); v = A.pick_volume(c, None)
    rows = []
    for p, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
        rows.append((p, dt))
    print('==', path, 'entries', len(rows), 'time %.1fs' % (time.time() - t0))
    if pat:
        rx = re.compile(pat, re.I)
        for p, dt in rows:
            if rx.search(p):
                print('  ', dt, p)
    return rows

r1 = ls('/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/rd_wifi.apfs', None)
print('--- all /lib and / dirs ---')
for p, dt in r1:
    if p.startswith('/lib') or p.count('/') <= 1:
        print('  ', dt, p)

if len(sys.argv) > 1 and sys.argv[1] == 'sys':
    r2 = ls('/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/baseline/system.apfs', r'metal|vulkan|hackios')