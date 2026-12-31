p = 'hkos_part_dxe.c'
s = open(p).read()
for tag in ['start', 'GPT sig', 'installing', 'no match']:
    s = s.replace('dbg("HKOSPartDxe: ' + tag + '\n");', 'dbg("HKOSPartDxe: ' + tag + '\\n");')
open(p, 'w').write(s)
print('fixed', s.count('\\n'))
