import sys, struct, re
import pefile, capstone

EFI = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\loader_logfix.efi"
pe = pefile.PE(EFI, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(EFI, "rb").read()
secs = []
for s in pe.sections:
    secs.append((base + s.VirtualAddress, s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Name.rstrip(b"\0").decode()))

def va2off(va):
    for sva, rva, vs, raw, rs, nm in secs:
        if sva <= va < sva + rs:
            return raw + (va - sva)
    return None

def off2va(off):
    for sva, rva, vs, raw, rs, nm in secs:
        if raw <= off < raw + rs:
            return sva + (off - raw)
    return None

text_sec = [s for s in secs if s[5] == ".text"][0]
tva, _, _, traw, trs, _ = text_sec
tcode = data[traw:traw + trs]
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
md.detail = True
insns = list(md.disasm(tcode, tva))
idx_by_addr = {ins.address: i for i, ins in enumerate(insns)}
print("base", hex(base), "text", hex(tva), "nins", len(insns))

def xrefs(lo, hi):
    """all insn addresses where an adrp+add/ldr computes an address in [lo,hi]"""
    out = []
    for i, ins in enumerate(insns):
        if ins.mnemonic != "adrp":
            continue
        page = ins.operands[1].imm
        reg = ins.reg_name(ins.operands[0].reg)
        if not (lo - 0x1000 <= page <= hi):
            continue
        for j in range(i + 1, min(i + 5, len(insns))):
            n = insns[j]
            if n.mnemonic == "add" and len(n.operands) >= 3 and n.operands[2].type == capstone.arm64.ARM64_OP_IMM and n.operands[2].imm >= 0:
                if n.reg_name(n.operands[0].reg) == reg:
                    tgt = page + n.operands[2].imm
                    if lo <= tgt <= hi:
                        out.append((n.address, tgt))
                break
            if n.mnemonic == "ldr" and len(n.operands) >= 2 and n.operands[1].type == capstone.arm64.ARM64_OP_MEM:
                if n.reg_name(n.operands[1].mem.base or 0) == reg:
                    tgt = page + n.operands[1].mem.disp
                    if lo <= tgt <= hi:
                        out.append((n.address, tgt))
                break
            if n.mnemonic in ("adrp", "b", "bl", "ret", "br", "blr"):
                break
    return out

def dump(lo, hi, with_hex=False):
    for ins in insns:
        if lo <= ins.address <= hi:
            hx = " ".join(f"{b:02x}" for b in ins.bytes).ljust(10)
            print(f"{ins.address:#x}: {hx} {ins.mnemonic} {ins.op_str}")

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "xref":
        lo = int(sys.argv[2], 16); hi = int(sys.argv[3], 16)
        for a, t in xrefs(lo, hi):
            print(hex(a), "->", hex(t))
    elif cmd == "dump":
        dump(int(sys.argv[2], 16), int(sys.argv[3], 16))
    elif cmd == "fn":
        # dump containing function: find prologue before address
        a = int(sys.argv[2], 16)
        i = idx_by_addr[a]
        s = i
        while s > 0 and not (insns[s].mnemonic == "stp" and "x29, x30" in insns[s].op_str and "[sp" in insns[s].op_str):
            s -= 1
        e = i
        while e + 1 < len(insns):
            e += 1
            if insns[e].mnemonic == "ret":
                break
        # may have multiple rets; dump to end of next few
        print("function", hex(insns[s].address), "->", hex(insns[e].address))
        dump(insns[s].address, insns[min(e + 2, len(insns) - 1)].address)