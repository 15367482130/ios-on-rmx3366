import struct, sys, bisect
import capstone

K = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\k_cur.bin"
d = open(K, "rb").read()
segs = [
    ("__TEXT", 0xfffffff007004000, 0x1d0000, 0x0, 0x1d0000),
    ("__DATA_CONST", 0xfffffff0071d4000, 0xf4000, 0x1d0000, 0xf4000),
    ("__TEXT_EXEC", 0xfffffff0072c8000, 0x964000, 0x2c4000, 0x964000),
    ("__DATA", 0xfffffff007c38000, 0x8c0000, 0xc34000, 0x74000),
    ("__BOOTDATA", 0xfffffff0084f8000, 0x4c000, 0xca8000, 0x4c000),
    ("__LINKEDIT", 0xfffffff0085d4000, 0x2f70a8, 0xd84000, 0x2f70a8),
]


def va2off(va):
    for nm, v, vs, fo, fs in segs:
        if v <= va < v + fs:
            return fo + (va - v)
    return None


def off2va(off):
    for nm, v, vs, fo, fs in segs:
        if fo <= off < fo + fs:
            return v + (off - fo)
    return None


def read(va, n=64):
    o = va2off(va)
    return d[o:o + n] if o is not None else None


def xrefs(target, text_segs=("__TEXT", "__TEXT_EXEC")):
    """find adrp+add/ldr referencing target"""
    res = []
    for nm, v, vs, fo, fs in segs:
        if nm not in text_segs:
            continue
        n = fs // 4
        words = struct.unpack_from("<%dI" % n, d, fo)
        tpage = target & ~0xfff
        for i in range(n):
            w = words[i]
            if (w & 0x9F000000) != 0x90000000:  # ADRP
                continue
            pc = v + i * 4
            immlo = (w >> 29) & 3
            immhi = (w >> 5) & 0x7FFFF
            imm = (immhi << 2) | immlo
            if imm & (1 << 20):
                imm -= 1 << 21
            page = (pc & ~0xfff) + (imm << 12)
            if page != tpage:
                continue
            # next few insns: look for add/ldr on same reg with correct imm
            rd = w & 0x1F
            for j in range(i + 1, min(i + 5, n)):
                w2 = words[j]
                if w2 == 0:
                    break
                # ADD (imm) 64-bit: sf=1 op=0 S=0 100010 shift=0? encoding 0x91000000 mask 0xFF800000
                if (w2 & 0xFFC00000) == 0x91000000 or (w2 & 0xFFC00000) == 0xF9400000:
                    # 0xF9400000 is LDR (imm) 64-bit; 0x91000000 ADD imm
                    rn = (w2 >> 5) & 0x1F
                    rt = w2 & 0x1F
                    if rn != rd:
                        continue
                    imm12 = (w2 >> 10) & 0xFFF
                    if (w2 & 0xFFC00000) == 0xF9400000:
                        # ldr uses scaled offset: shift by size (64-bit -> 3)
                        ea = page + (imm12 << 3)
                    else:
                        ea = page + imm12
                    if ea == target:
                        res.append((v + j * 4, pc))
                    break
                # stop scanning on branch/adrp
                if (w2 & 0x9F000000) == 0x90000000 or (w2 & 0x1C000000) in (0x14000000 & 0x1C000000,):
                    break
    return res


md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)


def dump(lo, hi, fd=sys.stdout):
    o = va2off(lo)
    code = d[o:o + (hi - lo) + 4]
    for ins in md.disasm(code, lo):
        fd.write("%x: %s %s\n" % (ins.address, ins.mnemonic, ins.op_str))
        if ins.address >= hi:
            break


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "xref":
        t = int(sys.argv[2], 16)
        for a, p in xrefs(t):
            print(hex(a), "adrp@", hex(p))
    elif cmd == "xrefstr":
        # target given as file offset of string in k_cur
        o = int(sys.argv[2], 16)
        t = off2va(o)
        print("va", hex(t), read(t, 48))
        for a, p in xrefs(t):
            print(hex(a), "adrp@", hex(p))
    elif cmd == "dump":
        dump(int(sys.argv[2], 16), int(sys.argv[3], 16))
    elif cmd == "ds":
        print(read(int(sys.argv[2], 16), 96))