import sys, struct, re
import pefile, capstone

EFI = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\loader_logfix.efi"
pe = pefile.PE(EFI, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
print("ImageBase", hex(base), "Entry", hex(base + pe.OPTIONAL_HEADER.AddressOfEntryPoint))
secs = []
for s in pe.sections:
    print("sec", s.Name.rstrip(b"\0"), hex(base + s.VirtualAddress), hex(s.Misc_VirtualSize), "raw", hex(s.PointerToRawData), hex(s.SizeOfRawData))
    secs.append((base + s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData))


def off2va(off):
    data = open(EFI, "rb").read()
    # find section containing raw offset
    for va, vs, raw, rs in secs:
        if raw <= off < raw + rs:
            return va + (off - raw)
    return None


def va2off(va):
    for sva, vs, raw, rs in secs:
        if sva <= va < sva + rs:
            return raw + (va - sva)
    return None


data = open(EFI, "rb").read()
# build code decode of .text
text = None
for va, vs, raw, rs in secs:
    if raw == 0x400:
        text = (va, data[raw:raw + rs], raw)
        break
tva, tcode, traw = text
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
md.detail = True
insns = list(md.disasm(tcode, tva))
print("insns", len(insns))

# string hits: map string VA -> text
strs = {}
for m in re.finditer(rb"[ -~]{4,}", data):
    va = off2va(m.start())
    if va:
        strs[m.group().decode("latin1")] = va

def xrefs_to(va_target):
    res = []
    # ADRP Xn, page ; ADD Xn, Xn, #lo12  or single LDR with adrp
    for i, ins in enumerate(insns):
        if ins.mnemonic == "adrp":
            try:
                page = ins.operands[1].imm
            except Exception:
                continue
            reg = ins.reg_name(ins.operands[0].reg)
            if page != (va_target & ~0xfff):
                continue
            for j in range(i + 1, min(i + 6, len(insns))):
                n = insns[j]
                if n.mnemonic in ("add", "ldr") and n.reg_name(n.operands[0].reg) == reg:
                    if n.mnemonic == "add" and len(n.operands) >= 3 and n.operands[2].type == capstone.arm64.ARM64_OP_IMM:
                        if page + n.operands[2].imm == va_target:
                            res.append(n.address)
                    elif n.mnemonic == "ldr" and len(n.operands) >= 2 and n.operands[1].type == capstone.arm64.ARM64_OP_MEM:
                        if n.operands[1].mem.base and ins.reg_name(n.operands[1].mem.base) == reg:
                            if page + n.operands[1].mem.disp == va_target:
                                res.append(n.address)
                    break
                if n.mnemonic == "adrp" or n.mnemonic.startswith("b"):
                    break
    return res

if __name__ == "__main__":
    for q in sys.argv[2:]:
        for s, va in strs.items():
            if q in s:
                xs = xrefs_to(va)
                print(f"{va:#x} {s!r} -> {[hex(x) for x in xs]}")
