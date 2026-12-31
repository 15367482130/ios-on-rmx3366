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

target_off = d.find(b"no partition information")
tva = off2va(target_off)
print("string off", hex(target_off), "va", hex(tva))

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
md.detail = True

for name, sva, vsz, ra, rsz in secs:
    if name != ".text":
        continue
    base = image_base + sva
    code = d[ra:ra + rsz]
    adrp_page = {}
    for ins in md.disasm(code, base):
        if ins.mnemonic == "adrp":
            try:
                dst = ins.operands[0].reg
                page = int(ins.op_str.split(",")[1].strip(), 0)
                adrp_page[(ins.address, dst)] = page
            except Exception:
                pass
        elif ins.mnemonic == "add" and len(ins.operands) == 3:
            try:
                src = ins.operands[1].reg
                key = (ins.address - 4, src)
                page = adrp_page.get(key)
                if page is not None:
                    addr = page + ins.operands[2].imm
                    if abs(addr - tva) < 0x80:
                        print("XREF at", hex(ins.address - 4), "->", hex(addr))
            except Exception:
                pass