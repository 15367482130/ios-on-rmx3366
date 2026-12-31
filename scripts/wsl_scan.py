#!/usr/bin/env python3
import re,struct
# any adr line in disassembly whose target is 0x100021314
pat = re.compile(r'^\s*([0-9a-f]+):\s+adr\s+x\d+,\s+#(-?\d+)')
hits=[]
for line in open('/tmp/launchd_dis.txt'):
    m=pat.search(line)
    if m:
        pc=int(m.group(1),16); imm=int(m.group(2))
        if pc+imm==0x100021314:
            hits.append(line.strip())
print("adr->0x100021314:", hits)
# bl/b to handler (direct call)
pat2=re.compile(r'^\s*([0-9a-f]+):\s+(bl|b)\s+0x([0-9a-f]+)')
h2=[]
for line in open('/tmp/launchd_dis.txt'):
    m=pat2.search(line)
    if m and int(m.group(3),16)==0x100021314:
        h2.append(line.strip())
print("direct branch:", h2)
# pointer words in file
data=open('/root/work/launchd.ios.orig.bak','rb').read()
needle=struct.pack('<Q',0x100021314)
i=0; offs=[]
while True:
    i=data.find(needle,i)
    if i<0: break
    offs.append(hex(i)); i+=1
print("pointer bytes at:", offs)
# also 4-byte? adrp/add pairs can't be found this way (two instructions). search all 'add xN, xM, #0x314' preceded by adrp
for i,line in enumerate(open('/tmp/launchd_dis.txt')):
    pass
