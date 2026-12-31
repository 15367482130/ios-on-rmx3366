import struct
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

tva = off2va(d.find(b"no partition information"))
print("tva", hex(tva))

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
for name, sva, vsz, ra, rsz in secs:
    if name != ".text":
        continue
    code = d[ra:ra + rsz]
    base = image_base + sva
    pages = {}
    for ins in md.disasm(code, base):
        if ins.mnemonic == "adrp":
            try:
                dst = ins.op_str.split(",")[0].strip()
                page = int(ins.op_str.split(",")[1].strip(), 0)
                pages[dst] = page
            except Exception:
                pass
        elif ins.mnemonic == "add":
            ops = [x.strip() for x in ins.op_str.split(",")]
            if len(ops) == 3 and ops[1] in pages:
                try:
                    imm = int(ops[2], 0)
                except Exception:
                    continue
                addr = pages[ops[1]] + imm
                if abs(addr - tva) < 0x200:
                    print("XREF", hex(ins.address), ins.mnemonic, ins.op_str)
        elif ins.mnemonic in ("ldr", "ldrb", "strb", "cbz", "cbnz", "bl", "b"):
            pass