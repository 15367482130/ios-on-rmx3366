import struct, sys, re
import capstone

K = r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\k_cur.bin"
d = open(K, "rb").read()
magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags, reserved = struct.unpack_from("<IiiIIIII", d, 0)
print("magic", hex(magic), "ncmds", ncmds, "filetype", filetype, "sizeofcmds", sizeofcmds)
off = 32
segs = []
symtab = None
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from("<II", d, off)
    if cmd == 0x19:  # LC_SEGMENT_64
        name = d[off + 8:off + 24].split(b"\0")[0].decode()
        vmaddr, vmsize, fileoff, filesize, maxprot, initprot, nsects, flags_ = struct.unpack_from("<QQQQiiII", d, off + 24)
        segs.append((name, vmaddr, vmsize, fileoff, filesize))
        # print(name, hex(vmaddr), hex(vmsize), hex(fileoff), hex(filesize))
    elif cmd == 0x2:  # LC_SYMTAB
        symoff, nsyms, stroff, strsize = struct.unpack_from("<IIII", d, off + 8)
        symtab = (symoff, nsyms, stroff, strsize)
        print("symtab", hex(symoff), nsyms, hex(stroff), strsize)
    off += cmdsize
print("total cmds end", off)
for s in segs:
    print("seg", s[0], hex(s[1]), hex(s[2]), hex(s[3]), hex(s[4]))
saved = {}
if symtab:
    symoff, nsyms, stroff, strsize = symtab
    strtab = d[stroff:stroff + strsize]
    for i in range(nsyms):
        n_strx, n_type, n_sect, n_desc, n_value = struct.unpack_from("<IBBHQ", d, symoff + i * 16)
        if n_type & 0xE0 == 0 and n_value == 0:
            continue
        nm = strtab[n_strx:strtab.find(b"\0", n_strx)].decode("latin1")
        saved.setdefault(nm, n_value)
print("symbols", len(saved))
import json
json.dump(saved, open(r"C:\Users\79908\WorkBuddy\2026-12-29-11-11-21\work\syms.json", "w"))

if len(sys.argv) > 1 and sys.argv[1] == "find":
    pat = sys.argv[2].lower()
    for nm, va in sorted(saved.items(), key=lambda kv: kv[1]):
        if pat in nm.lower():
            print(hex(va), nm)
