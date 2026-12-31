R='/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7'

# 1) revert organize_levels optimization, keep timing/split probes
p=R+'/src/compiler/nir/nir_lower_goto_ifs.c'
s=open(p).read()
start=s.index('   /* GOTO2_OPT1: frontier reference counts')
end=s.index('      assert(curr_level->blocks->entries);', start)+len('      assert(curr_level->blocks->entries);')
old='''   /* blocks that can be reached by the remaining blocks */
   struct set *remaining_frontier = _mesa_pointer_set_create(mem_ctx);

   /* targets of active skip path */
   struct set *skip_targets = _mesa_pointer_set_create(mem_ctx);

   list_inithead(levels);
   while (remaining->entries) {
      _mesa_set_clear(remaining_frontier, NULL);
      set_foreach(remaining, entry) {
         nir_block *remain_block = (nir_block *)entry->key;
         set_foreach(remain_block->dom_frontier, frontier_entry) {
            nir_block *frontier = (nir_block *)frontier_entry->key;
            if (frontier != remain_block) {
               _mesa_set_add(remaining_frontier, frontier);
            }
         }
      }

      struct strct_lvl *curr_level = rzalloc(mem_ctx, struct strct_lvl);
      curr_level->blocks = _mesa_pointer_set_create(curr_level);
      set_foreach(remaining, entry) {
         nir_block *candidate = (nir_block *)entry->key;
         if (!_mesa_set_search(remaining_frontier, candidate)) {
            _mesa_set_add(curr_level->blocks, candidate);
            _mesa_set_remove_key(remaining, candidate);
         }
      }

      curr_level->irreducible = !curr_level->blocks->entries;
      if (curr_level->irreducible) {
         handle_irreducible(remaining, curr_level,
                            routing->brk.reachable, mem_ctx);
      }
      assert(curr_level->blocks->entries);'''
s=s[:start]+old+s[end:]
open(p,'w').write(s)
print('reverted organize_levels')

# 2) silence dominance debug print
p=R+'/src/compiler/nir/nir_dominance.c'
s=open(p).read()
s=s.replace('if (impl->num_blocks > 150) fprintf(stderr, "DOMDBG', 'if (0 && impl->num_blocks > 150) fprintf(stderr, "DOMDBG')
open(p,'w').write(s)

# 3) fold per-pass progress+time
p=R+'/src/compiler/air/air_to_nir.c'
s=open(p).read()
if 'AIRDBG fold_p' not in s:
    old='''   do {
      host_iters++;
      progress = false;
      double qi0 = host_now_ms();
      double q0 = qi0;
      NIR_PASS(progress, c->nir, nir_copy_prop); pt[0] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(progress, c->nir, nir_opt_constant_folding); pt[1] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(progress, c->nir, nir_opt_algebraic);   /* bcsel(true, x, y), which is not all constant */
      pt[2] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(progress, c->nir, nir_opt_remove_phis); pt[3] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(progress, c->nir, nir_opt_dead_cf); pt[4] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(progress, c->nir, nir_opt_dce); pt[5] += host_now_ms()-q0; q0 = host_now_ms();
      progress |= forward_module_variables(c); fw += host_now_ms()-q0;
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG fold_iter i=%d ms=%.1f\\n", host_iters, host_now_ms()-qi0);
   } while (progress);'''
    new='''   do {
      host_iters++;
      progress = false;
      double qi0 = host_now_ms();
      double q0 = qi0;
      bool fp[7] = {0};
      NIR_PASS(fp[0], c->nir, nir_copy_prop); pt[0] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[1], c->nir, nir_opt_constant_folding); pt[1] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[2], c->nir, nir_opt_algebraic);   /* bcsel(true, x, y), which is not all constant */
      pt[2] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[3], c->nir, nir_opt_remove_phis); pt[3] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[4], c->nir, nir_opt_dead_cf); pt[4] += host_now_ms()-q0; q0 = host_now_ms();
      NIR_PASS(fp[5], c->nir, nir_opt_dce); pt[5] += host_now_ms()-q0; q0 = host_now_ms();
      fp[6] = forward_module_variables(c); fw += host_now_ms()-q0;
      progress = fp[0] || fp[1] || fp[2] || fp[3] || fp[4] || fp[5] || fp[6];
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG fold_iter i=%d ms=%.1f prog=%d%d%d%d%d%d%d\\n", host_iters, host_now_ms()-qi0, fp[0],fp[1],fp[2],fp[3],fp[4],fp[5],fp[6]);
   } while (progress);'''
    assert old in s
    s=s.replace(old,new,1)
    open(p,'w').write(s)
    open('/root/work/instantnoodle-xnu/tools/mesa/air/air_to_nir.c','w').write(s)
    print('patched fold probe')

# 4) lower_vars_to_ssa phase timers
p=R+'/src/compiler/nir/nir_lower_vars_to_ssa.c'
s=open(p).read()
if 'VARSDBG' not in s:
    s=s.replace('#include "nir_vla.h"\n', '#include "nir_vla.h"\n#include <time.h>\n#include <stdio.h>\nstatic double _vms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000.0+t.tv_nsec/1e6;}\n',1)
    old='''nir_lower_vars_to_ssa_impl(nir_function_impl *impl)
{
   struct lower_variables_state state;
'''
    new='''nir_lower_vars_to_ssa_impl(nir_function_impl *impl)
{
   double _vt0 = _vms(), _vt1, _vt2, _vt3, _vt4, _vt5, _vt6, _vt7, _vt8, _vt9;
   struct lower_variables_state state;
'''
    assert old in s
    s=s.replace(old,new,1)
    old2='''   bool progress = register_variable_uses(impl, &state);

   nir_metadata_require(impl, nir_metadata_block_index);
'''
    new2='''   bool progress = register_variable_uses(impl, &state);
   _vt1 = _vms();

   nir_metadata_require(impl, nir_metadata_block_index);
   _vt2 = _vms();
'''
    assert old2 in s
    s=s.replace(old2,new2,1)
    old3='''   if (!progress) {
      nir_metadata_preserve(impl, nir_metadata_all);
      return false;
   }

   nir_metadata_require(impl, nir_metadata_dominance);
'''
    new3='''   _vt3 = _vms();
   if (!progress) {
      nir_metadata_preserve(impl, nir_metadata_all);
      if (impl->num_blocks > 150) fprintf(stderr, "VARSDBG blocks=%u noprog scan1=%.1f bidx=%.1f scan2=%.1f\\n", impl->num_blocks, _vt1-_vt0, _vt2-_vt1, _vt3-_vt2);
      return false;
   }

   nir_metadata_require(impl, nir_metadata_dominance);
   _vt4 = _vms();
'''
    assert old3 in s
    s=s.replace(old3,new3,1)
    old4='''   register_variable_uses(impl, &state);

   state.phi_builder = nir_phi_builder_create(state.impl);
'''
    new4='''   register_variable_uses(impl, &state);
   _vt5 = _vms();

   state.phi_builder = nir_phi_builder_create(state.impl);
   _vt6 = _vms();
'''
    assert old4 in s
    s=s.replace(old4,new4,1)
    old5='''   rename_variables(&state);

   nir_phi_builder_finish(state.phi_builder);

   nir_metadata_preserve(impl, nir_metadata_control_flow);
'''
    new5='''   _vt7 = _vms();
   rename_variables(&state);
   _vt8 = _vms();

   nir_phi_builder_finish(state.phi_builder);
   _vt9 = _vms();
   if (impl->num_blocks > 150) fprintf(stderr, "VARSDBG blocks=%u scan1=%.1f bidx=%.1f scan2=%.1f dom=%.1f scan3=%.1f pbc=%.1f addv=%.1f rename=%.1f finish=%.1f vars=%d\\n", impl->num_blocks, _vt1-_vt0, _vt2-_vt1, _vt3-_vt2, _vt4-_vt3, _vt5-_vt4, _vt6-_vt5, _vt7-_vt6, _vt8-_vt7, _vt9-_vt8, 0);

   nir_metadata_preserve(impl, nir_metadata_control_flow);
'''
    assert old5 in s
    s=s.replace(old5,new5,1)
    open(p,'w').write(s)
    print('patched vars_to_ssa probe')
