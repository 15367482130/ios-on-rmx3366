p = '/root/work/instantnoodle-xnu/tools/nf/cell/overlay/xnu/files/bsd/dev/hk_mic.c'
s = open(p).read()

if 'VOICE_MAILBOX_PHYS' not in s:
    # headers
    s = s.replace('#include <miscfs/devfs/devfs.h>\n', '#include <miscfs/devfs/devfs.h>\n#include <mach/vm_param.h>\n#include <vm/memory_types.h>\n', 1)
    s = s.replace('extern vm_offset_t ml_io_map(vm_offset_t phys_addr, vm_size_t size);\n',
                  'extern vm_offset_t ml_io_map(vm_offset_t phys_addr, vm_size_t size);\n'
                  'extern vm_offset_t ml_io_map_unmappable(vm_offset_t phys_addr, vm_size_t size, unsigned int flags);\n', 1)
    s = s.replace('#define VOICE_MAILBOX_ALIGN     0x400000u\n',
                  '#define VOICE_MAILBOX_ALIGN     0x400000u\n'
                  '/*\n'
                  ' * The XNU VM here only manages memory above 4 GB (the loader places RAM from 0x200000000), so\n'
                  ' * kmem_alloc_contig() can never hand out a page below 4 GB.  The phone\'s Android device tree has a\n'
                  ' * reserved mailbox_region at 0xffc00000 (128 KB), which no OS image here maps; the DSP and the modem\n'
                  ' * only need its physical address.\n'
                  ' */\n'
                  '#define VOICE_MAILBOX_PHYS      0xffc00000ull\n', 1)
    old = '''\t\tvm_offset_t memory = 0;
\t\tuint64_t iova = 0;
\t\tunsigned waited = 0;
'''
    new = '''\t\tvm_offset_t memory = 0;
\t\tuint64_t memory_phys = 0;
\t\tuint64_t iova = 0;
\t\tunsigned waited = 0;
'''
    assert old in s
    s = s.replace(old, new, 1)
    old = '''\t\tif (memory == 0) {
\t\t\tsay("voice: no memory for the mailbox\\n");
\t\t\tthread_terminate(current_thread());
\t\t}
'''
    new = '''\t\tif (memory == 0) {
\t\t\tvm_offset_t io = ml_io_map_unmappable(VOICE_MAILBOX_PHYS, VOICE_MAILBOX_BYTES, VM_WIMG_WCOMB);

\t\t\tif (io != 0) {
\t\t\t\tbzero((void *)io, VOICE_MAILBOX_BYTES);
\t\t\t\tmemory = io;
\t\t\t\tmemory_phys = VOICE_MAILBOX_PHYS;
\t\t\t\tsay("voice: the mailbox from the device tree's region: %#llx (%u KB); the IO mapping is %#llx\\n", memory_phys, VOICE_MAILBOX_BYTES / 1024, (uint64_t)io);
\t\t\t} else {
\t\t\t\tsay("voice: no memory for the mailbox\\n");
\t\t\t\tthread_terminate(current_thread());
\t\t\t}
\t\t}
'''
    assert old in s
    s = s.replace(old, new, 1)
    old = '''\t\thk_cell_dma_sync((void *)memory, VOICE_MAILBOX_BYTES);
\t\tsay("voice: the mailbox's memory: %#llx\\n", kvtophys(memory));
\t\twhile (!hk_cell_map_contig(kvtophys(memory), VOICE_MAILBOX_BYTES, &iova) && waited < 300) {
'''
    new = '''\t\tif (memory_phys == 0) {
\t\t\tmemory_phys = kvtophys(memory);
\t\t\thk_cell_dma_sync((void *)memory, VOICE_MAILBOX_BYTES);
\t\t}
\t\tsay("voice: the mailbox's memory: %#llx\\n", memory_phys);
\t\twhile (!hk_cell_map_contig(memory_phys, VOICE_MAILBOX_BYTES, &iova) && waited < 300) {
'''
    assert old in s
    s = s.replace(old, new, 1)
    old = '''\t\tif (!hk_audio_dsp_map(kvtophys(memory), VOICE_MAILBOX_BYTES, &config.adsp)) {
'''
    new = '''\t\tif (!hk_audio_dsp_map(memory_phys, VOICE_MAILBOX_BYTES, &config.adsp)) {
'''
    assert old in s
    s = s.replace(old, new, 1)
    s = s.replace('VOICE_MAILBOX_BYTES / 1024, kvtophys(memory), config.adsp, iova, waited, answer.words[1]);',
                  'VOICE_MAILBOX_BYTES / 1024, memory_phys, config.adsp, iova, waited, answer.words[1]);', 1)
    old = '''\t\tmailbox_memory = memory;
\t\tmailbox_dsp = config.adsp;'''
    new = '''\t\tmailbox_memory = memory;
\t\tmailbox_phys = memory_phys;
\t\tmailbox_dsp = config.adsp;'''
    assert old in s
    s = s.replace(old, new, 1)
    old = '''\tif (voice >= 3) {
\t\tvoice_ready = true;'''
    new = '''\tif (voice >= 3) {
\t\tvoice_ready = true;'''
    # (mailbox_phys is held in the function's outer scope below)
    old = '''\tuint64_t mailbox_dsp = 0, mailbox_iova = 0;
'''
    new = '''\tuint64_t mailbox_dsp = 0, mailbox_iova = 0, mailbox_phys = 0;
'''
    assert old in s
    s = s.replace(old, new, 1)
    old = '''\t\t\t\tif (mailbox_mapped_generation != generation && hk_cell_map_contig(kvtophys(mailbox_memory), VOICE_MAILBOX_BYTES, &mailbox_iova)) {
'''
    new = '''\t\t\t\tif (mailbox_mapped_generation != generation && hk_cell_map_contig(mailbox_phys != 0 ? mailbox_phys : kvtophys(mailbox_memory), VOICE_MAILBOX_BYTES, &mailbox_iova)) {
'''
    assert old in s
    s = s.replace(old, new, 1)
    open(p, 'w').write(s)
    print('hk_mic.c patched')
else:
    print('already patched')
