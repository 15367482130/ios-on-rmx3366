import struct
d=open(r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1\itn-exp.bin','rb').read()
magic,size=struct.unpack_from('<II',d,0)
off,end=8,8+size
while off+24<=end:
    name=d[off:off+16].split(b'\0')[0].decode()
    if not name: break
    n,_=struct.unpack_from('<II',d,off+16)
    if name=='cmdline':
        c=d[off+24:off+24+n]
        print('raw len incl NUL',len(c))
        s=c.rstrip(b'\0').decode()
        print('str len',len(s))
        toks=s.split(' ')
        print(len(toks),'tokens')
        for t in toks: print('  [%s]'%t, len(t))
    off+=24+n+(-n%16)