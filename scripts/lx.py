import sys, struct
sys.path.insert(0, r'C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\baseline\ios-on-rmx3366-exp-v1\site-packages')
import pefile, capstone

EFI = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\loader_logfix.efi"
pe = pefile.PE(EFI, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(EFI, "rb").read()
secs = []
for s in pe.sections:
    secs.append((base + s.VirtualAddress, s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Name.rstrip(b"\0").decode()))
text_sec = [s for s in secs if s[5] == ".text"][0]
tva, _, vs, traw, trs, _ = text_sec
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
md.detail = True
insns = list(md.disasm(data[traw:traw + trs], tva))

def off2va(off):
    for sva, rva, vs, raw, rs, nm in secs:
        if raw <= off < raw + rs:
            return sva + (off - raw)
    return None

def find_str(s):
    b = s.encode() if isinstance(s, str) else s
    out = []
    p = 0
    while True:
        i = data.find(b, p)
        if i < 0: break
        out.append(i); p = i + 1
    return out

def refs(va):
    """all adrp+add/ldr insn addresses that compute exactly va"""
    out = []
    page = va & ~0xfff
    off = va - page
    for i, ins in enumerate(insns):
        if ins.mnemonic != 'adrp': continue
        if ins.operands[1].type != capstone.arm64.ARM64_OP_IMM: continue
        if ins.operands[1].imm != page: continue
        reg = ins.reg_name(ins.operands[0].reg)
        for j in range(i + 1, min(i + 5, len(insns))):
            n = insns[j]
            if n.mnemonic == 'add' and len(n.operands) >= 3 and n.operands[2].type == capstone.arm64.ARM64_OP_IMM:
                if n.reg_name(n.operands[0].reg) == reg and n.operands[2].imm == off:
                    out.append(n.address)
                break
            if n.mnemonic == 'ldr' and n.operands[1].type == capstone.arm64.ARM64_OP_MEM:
                if n.reg_name(n.operands[1].mem.base or 0) == reg and n.operands[1].mem.disp == off:
                    out.append(n.address)
                break
            if n.mnemonic in ('adrp', 'b', 'bl', 'ret', 'br', 'blr'): break
    return out

def dis(lo, hi):
    for ins in insns:
        if lo <= ins.address < hi:
            print('%x: %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'str':
        for s in sys.argv[2:]:
            for fo in find_str(s):
                va = off2va(fo)
                print('STR %r off=%x va=%x refs=%s' % (s, fo, va or 0, [hex(a) for a in refs(va)] if va else '-'))
    elif mode == 'dis':
        dis(int(sys.argv[2], 16), int(sys.argv[3], 16))
    elif mode == 'refs':
        va = int(sys.argv[2], 16)
        print([hex(a) for a in refs(va)])
    elif mode == 'callers':
        lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
        for ins in insns:
            if ins.mnemonic == 'bl' and ins.operands and ins.operands[0].type == capstone.arm64.ARM64_OP_IMM:
                if lo <= ins.operands[0].imm <= hi:
                    print('caller', hex(ins.address), '->', hex(ins.operands[0].imm))