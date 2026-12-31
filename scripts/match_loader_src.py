import re, sys

efi = set(m.group().decode('latin1') for m in re.finditer(rb'[ -~]{10,}', open('loader_logfix.efi', 'rb').read()))
# only strings that look like loader print() format strings
fmt = set(s for s in efi if ('%' in s and any(c.isalpha() for c in s)) or re.match(r'^(ufs|loader|usb|block|boot|oem|download|gpt|var_store|kernel)[: ]', s))

def cstr(p):
    s = open(p, encoding='utf-8', errors='replace').read()
    out = set()
    for m in re.finditer(r'print\s*\(\s*"((?:[^"\\]|\\.){8,})"', s):
        v = m.group(1).replace('\\n', '\n').replace('\\r', '\r').replace('\\t', '\t').replace('\\"', '"')
        for line in v.split('\n'):
            line = line.strip()
            if len(line) >= 8:
                out.add(line)
    return out

for p in sys.argv[1:]:
    b = cstr(p)
    inter = fmt & b
    print(f'{p}: fmt_strings={len(fmt)} print_literals={len(b)} match={len(inter)} ({len(inter)/len(fmt)*100:.1f}%)')
    miss = sorted(fmt - b)[:10]
    print('  missing sample:', miss)
