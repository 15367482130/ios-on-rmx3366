import re, shutil, os
R='/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7'
W='/root/work/instantnoodle-xnu/tools/mesa/air'

def rd(p):
    return open(p).read()
def wr(p,s):
    open(p,'w').write(s)

# ---- nir_lower_goto_ifs.c ----
p=R+'/src/compiler/nir/nir_lower_goto_ifs.c'
s=rd(p)
if 'GOTO2' not in s:
    s=s.replace('#include "nir_vla.h"\n', '#include "nir_vla.h"\n#include <time.h>\n#include <stdio.h>\nstatic double _g2ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000.0+t.tv_nsec/1e6;}\n',1)
    old='''   nir_foreach_block_unstructured(block, impl)
      nir_lower_phis_to_regs_block(block);

   nir_cf_list cf_list;
   nir_cf_extract(&cf_list, nir_before_impl(impl),
                  nir_after_impl(impl));

   /* From this point on, it's structured */
   impl->structured = true;

   nir_builder b = nir_builder_at(nir_before_impl(impl));

   void *mem_ctx = ralloc_context(b.shader);
'''
    new='''   double _t0 = _g2ms(), _t1, _tp, _te, _ts, _td, _tr, _tl;
   unsigned _nb = impl->num_blocks;
   nir_foreach_block_unstructured(block, impl)
      nir_lower_phis_to_regs_block(block);
   _t1 = _g2ms(); _tp = _t1 - _t0; _t0 = _t1;

   nir_cf_list cf_list;
   nir_cf_extract(&cf_list, nir_before_impl(impl),
                  nir_after_impl(impl));
   _t1 = _g2ms(); _te = _t1 - _t0; _t0 = _t1;

   /* From this point on, it's structured */
   impl->structured = true;

   nir_builder b = nir_builder_at(nir_before_impl(impl));

   void *mem_ctx = ralloc_context(b.shader);
'''
    assert old in s
    s=s.replace(old,new,1)
    old2='''   nir_structurize(routing, &b, start_block, mem_ctx);
   assert(routing->regular.fork == NULL);'''
    new2='''   nir_structurize(routing, &b, start_block, mem_ctx);
   _t1 = _g2ms(); _ts = _t1 - _t0; _t0 = _t1;
   assert(routing->regular.fork == NULL);'''
    assert old2 in s
    s=s.replace(old2,new2,1)
    old3='''   ralloc_free(mem_ctx);
   nir_cf_delete(&cf_list);

   nir_metadata_preserve(impl, nir_metadata_none);

   nir_repair_ssa_impl(impl);
   nir_lower_reg_intrinsics_to_ssa_impl(impl);

   return true;'''
    new3='''   ralloc_free(mem_ctx);
   nir_cf_delete(&cf_list);
   _t1 = _g2ms(); _td = _t1 - _t0; _t0 = _t1;

   nir_metadata_preserve(impl, nir_metadata_none);

   nir_repair_ssa_impl(impl);
   _t1 = _g2ms(); _tr = _t1 - _t0; _t0 = _t1;
   nir_lower_reg_intrinsics_to_ssa_impl(impl);
   _t1 = _g2ms(); _tl = _t1 - _t0;
   if (_nb > 150) fprintf(stderr, "GOTO2 blocks=%u phis=%.1f extract=%.1f struct=%.1f del=%.1f repair=%.1f lower=%.1f ms=%.1f\\n", _nb, _tp, _te, _ts, _td, _tr, _tl, _tp+_te+_ts+_td+_tr+_tl);

   return true;'''
    assert old3 in s
    s=s.replace(old3,new3,1)
    wr(p,s)
    print('patched goto_ifs')

# ---- air_to_nir.c ----
p=R+'/src/compiler/air/air_to_nir.c'
s=rd(p)
if 'AIRDBG inline_split' not in s:
    old='''   if (_mesa_hash_table_num_entries(c->fns)) {
      double di0 = host_now_ms();
      NIR_PASS(_, c->nir, nir_inline_functions);
      NIR_PASS(_, c->nir, nir_opt_deref);
      nir_remove_non_entrypoints(c->nir);
      NIR_PASS(_, c->nir, nir_lower_variable_initializers, nir_var_function_temp);
      NIR_PASS(_, c->nir, nir_split_var_copies);
      NIR_PASS(_, c->nir, nir_lower_var_copies);
      NIR_PASS(_, c->nir, nir_lower_vars_to_ssa);
      NIR_PASS(_, c->nir, nir_opt_dce);
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG inline ms=%.1f\\n", host_now_ms()-di0);
   }'''
    new='''   if (_mesa_hash_table_num_entries(c->fns)) {
      double di0 = host_now_ms(), dq = di0, d1;
      NIR_PASS(_, c->nir, nir_inline_functions);
      d1=host_now_ms(); double i_inline=d1-dq; dq=d1;
      NIR_PASS(_, c->nir, nir_opt_deref);
      d1=host_now_ms(); double i_deref=d1-dq; dq=d1;
      nir_remove_non_entrypoints(c->nir);
      d1=host_now_ms(); double i_rm=d1-dq; dq=d1;
      NIR_PASS(_, c->nir, nir_lower_variable_initializers, nir_var_function_temp);
      d1=host_now_ms(); double i_init=d1-dq; dq=d1;
      NIR_PASS(_, c->nir, nir_split_var_copies);
      d1=host_now_ms(); double i_split=d1-dq; dq=d1;
      NIR_PASS(_, c->nir, nir_lower_var_copies);
      d1=host_now_ms(); double i_copy=d1-dq; dq=d1;
      NIR_PASS(_, c->nir, nir_lower_vars_to_ssa);
      d1=host_now_ms(); double i_s2ssa=d1-dq; dq=d1;
      NIR_PASS(_, c->nir, nir_opt_dce);
      d1=host_now_ms(); double i_dce=d1-dq;
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG inline ms=%.1f\\n", d1-di0);
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG inline_split inline=%.1f deref=%.1f rm=%.1f init=%.1f split=%.1f copy=%.1f s2ssa=%.1f dce=%.1f\\n", i_inline, i_deref, i_rm, i_init, i_split, i_copy, i_s2ssa, i_dce);
   }'''
    assert old in s
    s=s.replace(old,new,1)
    # per-iteration fold delta
    oldf='''   do {
      host_iters++;
      progress = false;
      double q0 = host_now_ms();'''
    newf='''   do {
      host_iters++;
      progress = false;
      double qi0 = host_now_ms();
      double q0 = qi0;'''
    assert oldf in s
    s=s.replace(oldf,newf,1)
    oldf2='''      progress |= forward_module_variables(c); fw += host_now_ms()-q0;
   } while (progress);'''
    newf2='''      progress |= forward_module_variables(c); fw += host_now_ms()-q0;
      if (ap_dbg()) fprintf(ap_out(), "AIRDBG fold_iter i=%d ms=%.1f\\n", host_iters, host_now_ms()-qi0);
   } while (progress);'''
    assert oldf2 in s
    s=s.replace(oldf2,newf2,1)
    wr(p,s)
    open(W+'/air_to_nir.c','w').write(s)
    print('patched air_to_nir')
