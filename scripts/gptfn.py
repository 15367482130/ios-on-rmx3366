import sys, struct, re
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
print('text', hex(tva), hex(tva + trs), 'n', len(insns))

def callers_of(lo, hi):
    out = []
    for ins in insns:
        if ins.mnemonic in ('bl', 'b') and ins.operands and ins.operands[0].type == capstone.arm64.ARM64_OP_IMM:
            t = ins.operands[0].imm
            if lo <= t <= hi:
                out.append((ins.address, ins.mnemonic, t))
    return out

print('callers into 0xa1009b00..0xa1009f00:')
for a, m, t in callers_of(0xa1009b00, 0xa1009f00):
    print('  ', hex(a), m, hex(t))

mode = sys.argv[1] if len(sys.argv) > 1 else ''
if mode == 'dis':
    lo = int(sys.argv[2], 16); hi = int(sys.argv[3], 16)
    for ins in insns:
        if lo <= ins.address < hi:
            print('%x: %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
elif mode == 'str':
    # find data refs to strings around given va
    pass