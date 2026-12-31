p = '/root/work/instantnoodle-xnu/tools/nf/cell/instantnoodle_cell.c'
s = open(p).read()
old = '\tif (!smmu.on || !cell_started || smmu.next + size > DMA_SIZE - 4096) {\n\t\treturn false;\n\t}\n'
new = '\tif (!smmu.on || smmu.next + size > DMA_SIZE - 4096) {\n\t\treturn false;\n\t}\n'
assert old in s
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('map gate patched')
