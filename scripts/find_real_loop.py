import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

b = open('loader_logfix.efi', 'rb').read()
code = b[0x400:0x400 + 0xb018]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(code, 0xa1001000))

# find strings related to fastboot
for m in __import__('re').finditer(rb'(?:flash:|getvar:|unknown command|FAIL\x00|download:)[^\x00]{0,30}', b):
    o = m.start()
    if 0xb600 <= o < 0xf400:
        va = 0xa1000000 + 0xd000 + (o - 0xb600)
        print('str', hex(va), m.group()[:40])

# list all bl / b to fb_reply 0xa1007bd4 grouped by regions
calls = []
for i in ins:
    if i.mnemonic in ('bl', 'b') and i.op_str.strip() == '#0xa1007bd4':
        calls.append(i.address)
print('total calls/jmps to 0xa1007bd4:', len(calls))
# histogram by 0x400 buckets
buckets = {}
for a in calls:
    bkt = a & ~0xfff
    buckets[bkt] = buckets.get(bkt, 0) + 1
for k in sorted(buckets):
    print(f'page {k:#x}: {buckets[k]} calls to fb_reply')

# find unknown command string VA and its adrp+add refs
s = b.find(b'unknown command\x00')
if s >= 0:
    uva = 0xa1000000 + 0xd000 + (s - 0xb600)
    print('unknown command VA', hex(uva))
    for idx in range(len(ins)):
        if ins[idx].mnemonic != 'adrp':
            continue
        ps = ins[idx].op_str.split(',')
        rd = ps[0].strip()
        pg = int(ps[1].strip().lstrip('#'), 16)
        for j in range(idx + 1, min(idx + 8, len(ins))):
            if ins[j].mnemonic == 'add':
                jp = [p.strip() for p in ins[j].op_str.split(',')]
                if jp[1] == rd and jp[2].startswith('#') and pg + int(jp[2][1:], 0) == uva:
                    a = ins[idx].address
                    for x in ins[max(0, idx - 6):idx + 10]:
                        print(f'  {x.address:#x}: {x.mnemonic} {x.op_str}')
                    break
