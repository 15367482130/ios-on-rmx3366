p = '/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c'
s = open(p).read()
old = '''   const VkMemoryAllocateInfo mai = {
      .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
      .pNext = import ? &import_fd : NULL,
      .allocationSize = req.size,
      .memoryTypeIndex = type,
   };'''
new = '''   /*
    * Whole-screen render targets of an app's open/close animation differ by a few pixels
    * in height from frame to frame (1125x2102, 1125x2111, ...), so the exact-shape kept
    * image cache and the kernel's exact-size freed-buffer cache both miss, and every
    * 11 MB image costs 8-11 ms in gemNew allocating and zeroing fresh pages. Round large
    * own allocations up to a 4 MB bucket so those buffers are given back and reused by
    * the next frame instead. (Only the Vulkan allocation is rounded; the image's shape
    * and the texel data it holds are unchanged.)
    */
   VkDeviceSize alloc_size = req.size;
   if (!import && alloc_size >= (2u << 20) && alloc_size <= (16u << 20)) {
      const VkDeviceSize bucket = (4u << 20);
      alloc_size = (alloc_size + bucket - 1) & ~(bucket - 1);
   }
   const VkMemoryAllocateInfo mai = {
      .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
      .pNext = import ? &import_fd : NULL,
      .allocationSize = alloc_size,
      .memoryTypeIndex = type,
   };'''
assert old in s
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('patched air_vk.c')
