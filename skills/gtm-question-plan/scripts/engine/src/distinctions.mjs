import { uint, limits } from './contract.mjs';
import { compile, indexes, meter, pop } from './slates.mjs';

/**
 * At a gross target, find the smallest groups without a common acceptable
 * allocation. Each is an obstruction that an adequate answer must separate.
 * Ignore question costs and the list of allowed views for this lower bound.
 */
export function distinctions(m, target) {
  uint(target, limits.money * limits.actions, 'target');
  const budget = meter();
  const {full, rows} = compile(m, budget);
  const witness = Array(full + 1).fill(null);
  for (const row of rows) {
    let supported = row.support;
    row.value.forEach((v, i) => { if (v < target) supported &= ~(1 << i); });
    if (supported && !witness[supported]) witness[supported] = row.ids;
  }
  const names = mask => indexes(m, mask).map(i => m.worlds[i].id);
  const maximal = [];
  // Descending order guarantees all strict supersets were visited already.
  for (let mask = full; mask; mask--) {
    const known = witness[mask];
    let covered = false;
    for (let bit = 1; bit <= full; bit *= 2) {
      if (mask & bit) continue;
      const superset = witness[mask | bit];
      if (!superset) continue;
      witness[mask] = superset;
      covered = true;
      break;
    }
    if (!covered && known) maximal.push({worlds: names(mask), actions: known});
  }
  witness[0] = [];
  const obstructions = [];
  let impossible = false;
  for (let mask = 1; mask <= full; mask++) {
    if (witness[mask]) continue;
    const ids = indexes(m, mask);
    if (ids.some(i => !witness[mask ^ (1 << i)])) continue;
    if (ids.length === 1) impossible = true;
    obstructions.push({worlds: names(mask), removeOne: ids.map(i => ({
      without: m.worlds[i].id, actions: witness[mask ^ (1 << i)]}))});
  }

  const table = new Map([[0, []]]);
  function cover(mask) {
    if (table.has(mask)) return table.get(mask);
    let best = null;
    const bit = mask & -mask;
    for (let cell = mask; cell; cell = (cell - 1) & mask) {
      budget.step();
      if (!(cell & bit) || !witness[cell] || pop(cell) < m.policy.minCell) continue;
      const rest = cover(mask ^ cell);
      if (rest && (!best || 1 + rest.length < best.length)) {
        best = [{worlds: names(cell), actions: witness[cell]}, ...rest];
        if (best.length === 1) break;
      }
    }
    table.set(mask, best);
    return best;
  }
  const cells = impossible ? null : cover(full);
  return {target, lowerBound: cells?.length ?? null, cells, maximal, obstructions,
    status: impossible ? 'unattainable' : cells ? 'partition' : 'cell-limit'};
}
