import sys, struct
from capstone import *
from capstone.arm64 import *

PATH = sys.argv[1] if len(sys.argv) > 3 and sys.argv[3] == '-f' else 'work/dl_alioth_QcomPkg_Drivers_UFSDxe_UFSDxe.efi'
data = open(PATH, 'rb').read()
pe_off = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, pe_off+6)[0]
opt_size = struct.unpack_from('<H', data, pe_off+20)[0]
secs = []
for i in range(nsec):
    o = pe_off + 24 + opt_size + i*40
    name = data[o:o+8].rstrip(b'\0').decode()
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs.append((name, va, vs, rp, rs))

def rva2off(rva):
    for name, va, vs, rp, rs in secs:
        if va <= rva < va + max(vs, rs):
            return rp + (rva - va)
    return None

def read_cstr(rva):
    o = rva2off(rva)
    if o is None: return None
    end = data.find(b'\0', o)
    if end < 0 or end - o > 200: return None
    try:
        s = data[o:end].decode('ascii')
        if s and all(32 <= ord(c) < 127 for c in s):
            return s
    except Exception:
        pass
    return None

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True

def dis(start, end):
    off = rva2off(start)
    code = data[off:off + (end - start)]
    regs = {}
    out = []
    for ins in md.disasm(code, start):
        line = f"{ins.address:06x}: {ins.mnemonic:8s} {ins.op_str}"
        note = ""
        if ins.mnemonic == 'adrp':
            parts = ins.op_str.split(',')
            r = parts[0].strip()
            regs[r] = int(parts[1].strip().lstrip('#'), 16)
        elif ins.mnemonic == 'adr':
            parts = ins.op_str.split(',')
            r = parts[0].strip()
            try:
                regs[r] = int(parts[1].strip().lstrip('#'), 16)
                s = read_cstr(regs[r])
                if s: note = f' ; "{s}"'
            except Exception: pass
        elif ins.mnemonic == 'add' and len(ins.operands) == 3:
            op0, op1, op2 = ins.operands
            if op1.type == ARM64_OP_REG and op2.type == ARM64_OP_IMM and ins.reg_name(op1.reg) in regs:
                val = regs[ins.reg_name(op1.reg)] + op2.imm
                regs[ins.reg_name(op0.reg)] = val
                s = read_cstr(val)
                if s: note = f' ; "{s}" (0x{val:x})'
                else: note = f' ; -> 0x{val:x}'
        elif ins.mnemonic == 'mov' and len(ins.operands) == 2:
            op0, op1 = ins.operands
            if op0.type == ARM64_OP_REG:
                if op1.type == ARM64_OP_IMM:
                    regs[ins.reg_name(op0.reg)] = op1.imm & 0xffffffffffffffff
                elif op1.type == ARM64_OP_REG and ins.reg_name(op1.reg) in regs:
                    regs[ins.reg_name(op0.reg)] = regs[ins.reg_name(op1.reg)]
                else:
                    regs.pop(ins.reg_name(op0.reg), None)
        if ins.mnemonic in ('bl', 'b'):
            note += f' ; target 0x{ins.operands[0].imm:x}'
        if note:
            line += note
        out.append(line)
        if ins.operands and ins.operands[0].type == ARM64_OP_REG and ins.mnemonic not in ('cmp','cmn','tst','str','stp','strb','strh','cbz','cbnz','tbz','tbnz'):
            r = ins.reg_name(ins.operands[0].reg)
            if ins.mnemonic not in ('adrp','adr','add','mov'):
                regs.pop(r, None)
    return '\n'.join(out)

def find_xref(target_rva):
    """Find adrp+add or adr references to target_rva across .text"""
    for name, va, vs, rp, rs in secs:
        if name != '.text': continue
        code = data[rp:rp+rs]
        regs = {}
        for ins in md.disasm(code, va):
            if ins.mnemonic == 'adrp':
                parts = ins.op_str.split(',')
                regs[parts[0].strip()] = int(parts[1].strip().lstrip('#'), 16)
            elif ins.mnemonic == 'adr':
                parts = ins.op_str.split(',')
                try:
                    v = int(parts[1].strip().lstrip('#'), 16)
                    if v == target_rva:
                        print(f"ADR xref at {ins.address:#x}")
                    regs[parts[0].strip()] = v
                except Exception: pass
            elif ins.mnemonic == 'add' and len(ins.operands) == 3:
                op0, op1, op2 = ins.operands
                if op1.type == ARM64_OP_REG and op2.type == ARM64_OP_IMM and ins.reg_name(op1.reg) in regs:
                    val = regs[ins.reg_name(op1.reg)] + op2.imm
                    regs[ins.reg_name(op0.reg)] = val
                    if val == target_rva:
                        print(f"ADRP+ADD xref at {ins.address:#x}")
            elif ins.mnemonic == 'mov' and len(ins.operands) == 2:
                op0, op1 = ins.operands
                if op0.type == ARM64_OP_REG and op1.type == ARM64_OP_REG:
                    regs[ins.reg_name(op0.reg)] = regs.get(ins.reg_name(op1.reg), -1)
                elif op0.type == ARM64_OP_REG:
                    regs.pop(ins.reg_name(op0.reg), None)
            if ins.mnemonic in ('bl', 'blr', 'ret'):
                for r in list(regs.keys()):
                    if r.startswith('x') and int(r[1:]) < 19:
                        regs.pop(r, None)

if __name__ == '__main__':
    if sys.argv[2] == 'xref':
        find_xref(int(sys.argv[3], 16))
    else:
        s = int(sys.argv[2], 16)
        e = int(sys.argv[3], 16) if len(sys.argv) > 3 and sys.argv[3] != '-f' else s + 0x100
        print(dis(s, e))
