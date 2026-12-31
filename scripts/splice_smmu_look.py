import io, sys

P = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/xnu/files/bsd/dev/hk_ufshc.c'
BLK = r'C:/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/hc_smmu_block.c'

s = io.open(P, encoding='utf-8', newline='').read()
new = io.open(BLK, encoding='utf-8', newline='').read().replace('\r\n', '\n')
if '\r\n' in s:
    new = new.replace('\n', '\r\n')

m1 = '/* ---- read-only look at the apps SMMU'
m2 = '/* ---- the probe ---- */'
i = s.find(m1)
j = s.find(m2)
assert i >= 0 and j > i, (i, j)
s = s[:i] + new + s[j:]

# the call site: pass base/uefi list and area
old_call = 'hc_smmu_look();'
new_call = 'hc_smmu_look(((uint64_t)baseu << 32) | base, loader->area_pa);'
assert old_call in s
s = s.replace(old_call, new_call, 1)
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('patched')
