#!/bin/bash
O=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837
A="$O/config/allsymbols"
echo '=== CopyName in allsymbols ==='
grep -i 'CopyName' "$A" | head -20
echo '=== RegisterService in allsymbols ==='
grep -i 'RegisterService' "$A" | head -20
echo '=== _ZN count ==='
grep -c '^__ZN' "$A"
echo '=== IOKit.exports _ZN count ==='
grep -c '^__ZN' /root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/config/IOKit.exports
echo '=== first unique exports missing from allsymbols ==='
python3 - <<'PY'
A=set(open('/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/config/allsymbols').read().split())
E=[l.strip() for l in open('/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/config/IOKit.exports') if l.strip().startswith('_')]
miss=[s for s in E if s not in A]
print('exports',len(E),'missing',len(miss))
for s in miss[:8]: print(' ',s[:120])
PY
