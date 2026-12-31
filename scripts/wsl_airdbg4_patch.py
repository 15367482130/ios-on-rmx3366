P = '/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c'
s = open(P).read()
if 'rk: compute_create' in s:
    print('already patched')
    raise SystemExit(0)


def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)

header = '''
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int rk_on(void)
{
   static int v = -1;
   if (v < 0) {
      const char *n = getprogname();
      v = (n && (strstr(n, "Poster") || strstr(n, "Collection"))) ? 1 : 0;
   }
   return v;
}
#define RK(...) do { if (rk_on()) rwa_console(__VA_ARGS__); } while (0)
'''

rep('''   if (fd >= 0 && n > 0)
      (void)!write(fd, line, MIN2((size_t)n, sizeof(line) - 1));
}
''', '''   if (fd >= 0 && n > 0)
      (void)!write(fd, line, MIN2((size_t)n, sizeof(line) - 1));
}
''' + header)

rep('''compute_create(struct rwa_device *device, const void *bitcode, size_t size, const char *entry,
               const struct rwa_function_constant *given, unsigned given_count, unsigned is_given,
               const struct air_stitch_node *stitched, unsigned stitched_count,
               struct rwa_compute_info *info, char *why, size_t why_size)
{
   if (!device) {''', '''compute_create(struct rwa_device *device, const void *bitcode, size_t size, const char *entry,
               const struct rwa_function_constant *given, unsigned given_count, unsigned is_given,
               const struct air_stitch_node *stitched, unsigned stitched_count,
               struct rwa_compute_info *info, char *why, size_t why_size)
{
   RK("rk: compute_create entry=%s size=%zu given=%u is_given=%u stitched=%u\\n", entry ? entry : "?", size, given_count, is_given, stitched_count);
   if (!device) {''')

rep('''      compute->nir = air_to_nir(compute->mem_ctx, bitcode, size, entry, &options,
                                device->nir_options, &compute->info, &error);
''', '''      compute->nir = air_to_nir(compute->mem_ctx, bitcode, size, entry, &options,
                                device->nir_options, &compute->info, &error);
      RK("rk: compute_create air_to_nir returned ok=%d err=%s\\n", compute->nir != NULL, error ? error : "-");
''')

rep('''   const uint64_t pipeline_began = rwa_now_us();
   VkResult r = device->vk.CreateComputePipelines(device->dev, cache, 1, &ci, NULL,
                                                  &p);
''', '''   const uint64_t pipeline_began = rwa_now_us();
   RK("rk: CreateComputePipelines for %s begin cache=%d cached=%zu\\n", compute->stage.name, cache != VK_NULL_HANDLE, cached_size);
   VkResult r = device->vk.CreateComputePipelines(device->dev, cache, 1, &ci, NULL,
                                                  &p);
   RK("rk: CreateComputePipelines rc=%d %llu ms\\n", (int)r, (unsigned long long)((rwa_now_us() - pipeline_began) / 1000));
''')

rep('''                  const struct rwa_render_shape *shape,
                  struct rwa_render_info *info, char *why, size_t why_size)
{
   if (!shape) {''', '''                  const struct rwa_render_shape *shape,
                  struct rwa_render_info *info, char *why, size_t why_size)
{
   RK("rk: render_create vs=%zu fs=%zu\\n", vertex_size, fragment_size);
   if (!shape) {''')

rep('''   struct rwa_device *device = compute->device;
   const char *name = compute->info.entry_point ? compute->info.entry_point : "the shader";
''', '''   struct rwa_device *device = compute->device;
   const char *name = compute->info.entry_point ? compute->info.entry_point : "the shader";
   RK("rk: dispatch_buffers entry=%s groups=%ux%ux%u size=%ux%ux%u\\n", name, groups[0], groups[1], groups[2], group_size[0], group_size[1], group_size[2]);
''')

rep('''rwa_texture_create(struct rwa_device *device, const struct rwa_texture_shape *shape,
                   char *why, size_t why_size)
{
   return texture_of_shape(device, shape, NULL, why, why_size);''', '''rwa_texture_create(struct rwa_device *device, const struct rwa_texture_shape *shape,
                   char *why, size_t why_size)
{
   RK("rk: texture_create enter\\n");
   return texture_of_shape(device, shape, NULL, why, why_size);''')

rep('''   if (surface_id <= 0) {
      say(why, why_size, "IOSurface %d is not a surface: an ID of zero is what a surface "''', '''   RK("rk: texture_from_surface id=%d offset=%u row=%u\\n", surface_id, offset, row_bytes);
   if (surface_id <= 0) {
      say(why, why_size, "IOSurface %d is not a surface: an ID of zero is what a surface "''')

rep('''rwa_device_open(char *why, size_t why_size)
{
   struct rwa_device *device = calloc(1, sizeof(*device));''', '''rwa_device_open(char *why, size_t why_size)
{
   RK("rk: device_open enter\\n");
   struct rwa_device *device = calloc(1, sizeof(*device));''')

rep('''rwa_module_function_constants(struct rwa_device *device, const void *bitcode, size_t size,''', '''rwa_module_function_constants(struct rwa_device *device, const void *bitcode, size_t size,''')

open(P, 'w').write(s)
print('patched air_vk ok', len(s))