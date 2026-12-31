import sys, zlib, struct, collections
raw=open(sys.argv[1],"rb").read()
W,H=1080,2400
assert len(raw)==W*H*4, len(raw)
# stats + build RGB row-major
rows=[]
cnt=collections.Counter()
for y in range(H):
    row=raw[y*W*4:(y+1)*W*4]
    # BGRA -> RGB
    line=bytearray(W*3)
    line[0::3]=row[2::4]; line[1::3]=row[1::4]; line[2::3]=row[0::4]
    rows.append(bytes(line))
    if y%20==0:
        for x in range(0,W,20):
            cnt[(row[x*4+2]//32,row[x*4+1]//32,row[x*4]//32)]+=1
print("top colors (r,g,b)/32:", cnt.most_common(6))
def png(path,W,H,rows):
    def chunk(t,d):
        c=struct.pack(">I",len(d))+t+d
        return c+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)
    out=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",W,H,8,2,0,0,0))
    scan=b"".join(b"\x00"+r for r in rows)
    out+=chunk(b"IDAT",zlib.compress(scan,6))+chunk(b"IEND",b"")
    open(path,"wb").write(out)
png(sys.argv[2],W,H,rows)
print("wrote", sys.argv[2])
