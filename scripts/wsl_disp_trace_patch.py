#!/usr/bin/env python3
# b34: print the steps of a compute dispatch and every fence wait (enter, return, elapsed ms)
M = "/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7/src/compiler/air/air_vk.c"
s = open(M, "r", errors="replace").read()
if "HK_DISP_TRACE" in s:
    print("already"); raise SystemExit(0)
reps = [
("""   VkPipeline pipeline = compute_pipeline_for(compute, group_size, why, why_size);
   if (!pipeline)
      goto refused;
   struct rwa_fence *cmd = record_begin(device, why, why_size);
   if (!cmd)
      goto refused;
""",
"""   RK("rk: disp pre-pipeline\\n"); /* HK_DISP_TRACE */
   VkPipeline pipeline = compute_pipeline_for(compute, group_size, why, why_size);
   if (!pipeline)
      goto refused;
   RK("rk: disp pipeline ok\\n");
   struct rwa_fence *cmd = record_begin(device, why, why_size);
   if (!cmd)
      goto refused;
   RK("rk: disp record_begin ok\\n");
"""),
("""   device->vk.CmdDispatch(cmd->cmd, groups[0], groups[1], groups[2]);
   return recorded(device, "dispatch", why, why_size);
""",
"""   device->vk.CmdDispatch(cmd->cmd, groups[0], groups[1], groups[2]);
   RK("rk: disp cmd done, recorded() begin\\n");
   int rk_rc = recorded(device, "dispatch", why, why_size);
   RK("rk: disp recorded() rc=%d\\n", rk_rc);
   return rk_rc;
"""),
("""   VkResult r = device->vk.WaitForFences(device->dev, 1, &fence->fence, VK_TRUE,
                                         RWA_FENCE_TIMEOUT_NS);
   if (r == VK_SUCCESS)
      return 0;
""",
"""   RK("rk: fence_wait enter %p\\n", (void *)fence->fence); /* HK_DISP_TRACE */
   uint64_t rk_fw0 = rk_ms();
   VkResult r = device->vk.WaitForFences(device->dev, 1, &fence->fence, VK_TRUE,
                                         RWA_FENCE_TIMEOUT_NS);
   RK("rk: fence_wait rc=%d elapsed=%llu ms\\n", (int)r, (unsigned long long)(rk_ms() - rk_fw0));
   if (r == VK_SUCCESS)
      return 0;
"""),
("""      const uint64_t submit_began = rwa_now_us();
      r = device->vk.QueueSubmit(device->queue, 1, &si, s->fence);
      RWA_COUNT(RWA_STAT_SUBMIT_US, rwa_now_us() - submit_began);
""",
"""      const uint64_t submit_began = rwa_now_us();
      RK("rk: qsubmit enter n=%u\\n", n); /* HK_DISP_TRACE */
      r = device->vk.QueueSubmit(device->queue, 1, &si, s->fence);
      RK("rk: qsubmit rc=%d\\n", (int)r);
      RWA_COUNT(RWA_STAT_SUBMIT_US, rwa_now_us() - submit_began);
"""),
]
for old, new in reps:
    assert old in s, old[:60]
    s = s.replace(old, new, 1)
open(M, "w").write(s)
print("dispatch trace on")