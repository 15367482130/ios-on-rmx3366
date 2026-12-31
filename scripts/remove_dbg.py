p = 'hkos_part_dxe.c'
s = open(p).read()
# remove dbg helper block
i = s.find('/* debug marker straight into xnuloader')
j = s.find('struct gpt_header {')
assert i != -1 and j > i
s = s[:i] + s[j:]
# remove dbg/dbg_hex call lines
lines = s.splitlines()
out = []
for ln in lines:
    st = ln.strip()
    if st.startswith('dbg(') or st.startswith('dbg_hex('):
        continue
    out.append(ln)
s = '\n'.join(out) + '\n'
open(p, 'w').write(s)
print('removed debug calls, lines', len(out))
