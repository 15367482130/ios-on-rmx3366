#!/bin/bash
BIN=/root/theos/toolchain/linux/iphone/bin
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
M="$W/mach-native-write"
A=$("$BIN/llvm-nm" "$M" | awk '/ _ufshc_switch_in$/{print "0x"$1}')
S=$(printf '%d' "$A")
STOP=$(printf '0x%x' $((S + 8192)))
"$BIN/llvm-objdump" -d --start-address="$A" --stop-address="$STOP" "$M" | awk '/<[^>]+>:/{fn=$2} {print}' > "$W/sw_in_check.dis"
python3 - "$W/sw_in_check.dis" <<'EOF'
import re, sys
lines=open(sys.argv[1]).read().splitlines()
calls=[]
inside=False
for l in lines:
    if '<_ufshc_switch_in>:' in l:
        inside=True
    elif inside and re.search(r'<[^>]+>:$', l.strip()):
        break
    if inside and '\tbl\t' in l:
        calls.append(l.strip())
print('total bl calls inside ufshc_switch_in:', len(calls))
names=sorted(set(re.findall(r'<([^>]+)>', '\n'.join(calls))[i] if False else c for c in []))
syms=set()
for c in calls:
    m=re.search(r'<([^>]+)>', c)
    if m: syms.add(m.group(1))
print('unique call target symbols:', sorted(syms))
bad=[s for s in syms if any(k in s.lower() for k in ('map','zalloc','kalloc','alloc','kvtophys','vm_','pmap'))]
print('forbidden allocation/mapping calls:', bad)
EOF
