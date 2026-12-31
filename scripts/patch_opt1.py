R='/root/work/instantnoodle-xnu/xnu-deps/build/mesa/mesa-25.0.7'
p=R+'/src/compiler/nir/nir_lower_goto_ifs.c'
s=open(p).read()

if 'GOTO2_OPT1' not in s:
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
      assert(curr_level->blocks->entries);
'''
    new='''   /* GOTO2_OPT1: frontier reference counts make the topological layering
    * linear instead of rescanning every remaining block and frontier per level.
    */
   unsigned *frontier_count = rzalloc_array(mem_ctx, unsigned, impl->num_blocks);
   nir_block **ready = ralloc_array(mem_ctx, nir_block *, impl->num_blocks);
   unsigned ready_head = 0, ready_tail = 0;

   set_foreach(remaining, entry) {
      nir_block *remain_block = (nir_block *)entry->key;
      set_foreach(remain_block->dom_frontier, frontier_entry) {
         nir_block *frontier = (nir_block *)frontier_entry->key;
         if (frontier != remain_block)
            frontier_count[frontier->index]++;
      }
   }
   set_foreach(remaining, entry) {
      nir_block *candidate = (nir_block *)entry->key;
      if (!frontier_count[candidate->index])
         ready[ready_tail++] = candidate;
   }

   /* targets of active skip path */
   struct set *skip_targets = _mesa_pointer_set_create(mem_ctx);

   list_inithead(levels);
   while (remaining->entries) {
      struct strct_lvl *curr_level = rzalloc(mem_ctx, struct strct_lvl);
      curr_level->blocks = _mesa_pointer_set_create(curr_level);
      if (ready_head < ready_tail) {
         const unsigned level_end = ready_tail;
         while (ready_head < level_end) {
            nir_block *candidate = ready[ready_head++];
            if (_mesa_set_search(remaining, candidate)) {
               _mesa_set_add(curr_level->blocks, candidate);
               _mesa_set_remove_key(remaining, candidate);
            }
         }
      } else {
         curr_level->irreducible = true;
         handle_irreducible(remaining, curr_level,
                            routing->brk.reachable, mem_ctx);
         /* handle_irreducible pruned remaining (including outside blocks);
          * rebuild the frontier counts for what is left. */
         memset(frontier_count, 0, impl->num_blocks * sizeof(unsigned));
         ready_head = ready_tail = 0;
         set_foreach(remaining, entry) {
            nir_block *remain_block = (nir_block *)entry->key;
            set_foreach(remain_block->dom_frontier, frontier_entry) {
               nir_block *frontier = (nir_block *)frontier_entry->key;
               if (frontier != remain_block)
                  frontier_count[frontier->index]++;
            }
         }
         set_foreach(remaining, entry) {
            nir_block *candidate = (nir_block *)entry->key;
            if (!frontier_count[candidate->index])
               ready[ready_tail++] = candidate;
         }
         goto have_level;
      }
      curr_level->irreducible = false;

      set_foreach(curr_level->blocks, blocks_entry) {
         nir_block *cur = (nir_block *)blocks_entry->key;
         set_foreach(cur->dom_frontier, frontier_entry) {
            nir_block *frontier = (nir_block *)frontier_entry->key;
            if (frontier == cur)
               continue;
            if (frontier_count[frontier->index])
               frontier_count[frontier->index]--;
            if (!frontier_count[frontier->index] &&
                _mesa_set_search(remaining, frontier))
               ready[ready_tail++] = frontier;
         }
      }
have_level:
      assert(curr_level->blocks->entries);
'''
    assert old in s
    s=s.replace(old,new,1)
    old2='''   bool _rep = nir_repair_ssa_impl(impl);'''
    # not present yet; instead replace call
    s=s.replace('''   nir_repair_ssa_impl(impl);
   _t1 = _g2ms(); _tr = _t1 - _t0; _t0 = _t1;''','''   bool _rep = nir_repair_ssa_impl(impl);
   _t1 = _g2ms(); _tr = _t1 - _t0; _t0 = _t1;''',1)
    s=s.replace('''   if (_nb > 150) fprintf(stderr, "GOTO2 blocks=%u phis=%.1f extract=%.1f struct=%.1f del=%.1f repair=%.1f lower=%.1f ms=%.1f\\n", _nb, _tp, _te, _ts, _td, _tr, _tl, _tp+_te+_ts+_td+_tr+_tl);''','''   if (_nb > 150) fprintf(stderr, "GOTO2 blocks=%u phis=%.1f extract=%.1f struct=%.1f del=%.1f repair=%.1f(rp=%d) lower=%.1f ms=%.1f\\n", _nb, _tp, _te, _ts, _td, _tr, (int)_rep, _tl, _tp+_te+_ts+_td+_tr+_tl);''',1)
    open(p,'w').write(s)
    print('patched organize_levels')

# dominance timing
p=R+'/src/compiler/nir/nir_dominance.c'
s=open(p).read()
if 'DOMDBG' not in s:
    s=s.replace('#include "nir.h"\n','#include "nir.h"\n#include <time.h>\n#include <stdio.h>\nstatic double _dms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000.0+t.tv_nsec/1e6;}\n',1)
    old='''   nir_metadata_require(impl, nir_metadata_block_index);

   nir_foreach_block_unstructured(block, impl) {
      init_block(block, impl);
   }

   bool progress = true;
   while (progress) {
      progress = false;
      nir_foreach_block_unstructured(block, impl) {
         if (block != nir_start_block(impl))
            progress |= calc_dominance(block);
      }
   }

   nir_foreach_block_unstructured(block, impl) {
      calc_dom_frontier(block);
   }

   nir_block *start_block = nir_start_block(impl);
   start_block->imm_dom = NULL;

   calc_dom_children(impl);

   uint32_t dfs_index = 1;
   calc_dfs_indicies(start_block, &dfs_index);'''
    new='''   double _t0 = _dms();
   nir_metadata_require(impl, nir_metadata_block_index);

   nir_foreach_block_unstructured(block, impl) {
      init_block(block, impl);
   }
   double _t1 = _dms();

   bool progress = true;
   unsigned _it = 0;
   while (progress) {
      _it++;
      progress = false;
      nir_foreach_block_unstructured(block, impl) {
         if (block != nir_start_block(impl))
            progress |= calc_dominance(block);
      }
   }
   double _t2 = _dms();

   nir_foreach_block_unstructured(block, impl) {
      calc_dom_frontier(block);
   }
   double _t3 = _dms();

   nir_block *start_block = nir_start_block(impl);
   start_block->imm_dom = NULL;

   calc_dom_children(impl);
   double _t4 = _dms();

   uint32_t dfs_index = 1;
   calc_dfs_indicies(start_block, &dfs_index);
   double _t5 = _dms();
   if (impl->num_blocks > 150) fprintf(stderr, "DOMDBG blocks=%u idx=%.1f iter=%.1f(n=%u) front=%.1f child=%.1f dfs=%.1f tot=%.1f\\n", impl->num_blocks, _t1-_t0, _t2-_t1, _it, _t3-_t2, _t4-_t3, _t5-_t4, _t5-_t0);'''
    assert old in s
    s=s.replace(old,new,1)
    open(p,'w').write(s)
    print('patched dominance timing')
