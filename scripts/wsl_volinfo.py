import sys
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A
for p in ['/root/work/system_full.apfs', '/root/work/rd_wifi.apfs']:
    c = A.Container(p)
    print(p, 'block', c.block_size, 'blocks', c.nx['block_count'], 'nxsize', c.nx['block_count'] * c.block_size)
    for v in c.volumes():
        print('  vol', v.index, repr(v.volname), type(v).__name__)
        print('    attrs:', [a for a in dir(v) if not a.startswith('__')][:40])
        break
    break