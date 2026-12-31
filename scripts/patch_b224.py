p = '/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c'
s = open(p).read()
old = '''static void
image_keep(struct rwa_device *device, const struct rwa_image_key *key, VkImage image, VkDeviceMemory memory)
{
   VkMemoryRequirements req;
   device->vk.GetImageMemoryRequirements(device->dev, image, &req);
   if (req.size <= RWA_KEPT_BYTES) {'''
new = '''static void
image_keep(struct rwa_device *device, const struct rwa_image_key *key, VkImage image, VkDeviceMemory memory)
{
   VkMemoryRequirements req;
   device->vk.GetImageMemoryRequirements(device->dev, image, &req);
   /*
    * App open/close animations make whole-screen targets whose height changes every frame
    * (1125x2102, 1125x2111, 1125x2113, ...); an exact-shape cache never hits, and keeping
    * these 2-16 MB images here also keeps their rounded 4 MB-bucket buffers out of the
    * kernel's freed-buffer cache (gemNew), so every frame allocates 10 ms anew. Give them
    * back at once instead: the next frame of the same bucket takes the kept buffer from
    * the kernel. Larger MSAA targets (44/55 MB) and small textures still stay in this
    * exact-shape pool as before.
    */
   if (req.size >= (2u << 20) && req.size <= (16u << 20)) {
      device->vk.DestroyImage(device->dev, image, NULL);
      device->vk.FreeMemory(device->dev, memory, NULL);
      return;
   }
   if (req.size <= RWA_KEPT_BYTES) {'''
assert old in s
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('patched image_keep')
