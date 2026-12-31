import sys, os, time
sys.path.insert(0, '/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs')
import apfs as A

path = '/root/work/ios165/rootfs.dmg'
outdir = '/root/work/metallibs'
WANT_SUFFIX = (
    'System/Library/Frameworks/QuartzCore.framework/default.metallib',
    'System/Library/PrivateFrameworks/AppleCVAPhoto.framework/Resources/cvadepth-iOS.metallib',
    'System/Library/Frameworks/MetalPerformanceShaders.framework/Frameworks/MPSCore.framework/default.metallib',
    'System/Library/Frameworks/MetalPerformanceShaders.framework/Frameworks/MPSImage.framework/default.metallib',
)
t0 = time.time()
c = A.Container(path)
v = A.pick_volume(c, None)
print('volume', v.volname if hasattr(v, 'volname') else v, 't=%.1f' % (time.time() - t0))
found = {}
allmeta = []
for p, name, fid, dt in A.walk(v, getattr(A, 'ROOT_DIR_INO_NUM', 2), path=''):
    if name.endswith('.metallib'):
        allmeta.append((p, dt))
        for w in WANT_SUFFIX:
            if p.endswith(w):
                found[w] = (p, fid, dt)
print('walk done t=%.1f, metallib count %d' % (time.time() - t0, len(allmeta)))
for w in WANT_SUFFIX:
    if w in found:
        p, fid, dt = found[w]
        ino = v.inode(fid)
        data = ino.contents() if dt == 8 else b''
        dst = os.path.join(outdir, w)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
        print('GOT %s  size=%d mode=%s' % (w, len(data), oct(ino.mode)))
    else:
        print('MISSING', w)
print('t=%.1f' % (time.time() - t0))