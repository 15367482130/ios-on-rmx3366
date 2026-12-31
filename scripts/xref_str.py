import struct, sys
import capstone

EFI = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\loader_logfix.efi"
d = open(EFI, "rb").read()
pe = struct.unpack_from("<I", d, 0x3C)[0]
nsec = struct.unpack_from("<H", d, pe + 6)[0]
optsz = struct.unpack_from("<H", d, pe + 20)[0]
opt = pe + 24
image_base = struct.unpack_from("<Q", d, opt + 24)[0]
so = opt + optsz
secs = []
for i in range(nsec):
    name = d[so:so+8].rstrip(b"\0").decode()
    vsz, va, rsz, ra = struct.unpack_from("<IIII", d, so + 8)
    secs.append((name, va, vsz, ra, rsz))
    so += 40

def off2va(off):
    for name, va, vsz, ra, rsz in secs:
        if ra <= off < ra + rsz:
            return image_base + va + (off - ra)
    return None

def va2off(va):
    rva = va - image_base
    for name, sva, vsz, ra, rsz in secs:
        if sva <= rva < sva + rsz:
            return ra + (rva - sva)
    return None

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
txt = [(name, sva, ra, rsz) for name, sva, vsz, ra, rsz in secs if name == ".text"]

def insns():
    for name, sva, ra, rsz in txt:
        yield from md.disasm(d[ra:ra + rsz], image_base + sva)

def find_xrefs(tva):
    pages = {}
    out = []
    for ins in insns():
        if ins.mnemonic == "adrp":
            parts = ins.op_str.split(",")
            try:
                pages[parts[0].strip()] = int(parts[1].strip().lstrip("#"), 0)
            except Exception:
                pass
        elif ins.mnemonic == "add":
            ops = [x.strip() for x in ins.op_str.split(",")]
            if len(ops) == 3 and ops[1] in pages:
                try:
                    imm = int(ops[2].lstrip("#"), 0)
                except Exception:
                    continue
                if pages[ops[1]] + imm == tva:
                    out.append(ins.address)
    return out

if __name__ == "__main__":
    pat = sys.argv[1].encode()
    i = d.find(pat)
    tva = off2va(i)
    print("found at off", hex(i), "va", hex(tva))
    xs = find_xrefs(tva)
    print("xrefs:", [hex(x) for x in xs])
    allins = list(insns())
    for x in xs[:5]:
        idx = [k for k, q in enumerate(allins) if q.address == x][0]
        print("---- context around", hex(x))
        for k in range(max(0, idx - 45), min(len(allins), idx + 5)):
            print("   %x  %s %s" % (allins[k].address, allins[k].mnemonic, allins[k].op_str))