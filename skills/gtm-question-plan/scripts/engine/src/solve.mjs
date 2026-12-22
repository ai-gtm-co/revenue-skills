import { requireThat, uint, list } from './contract.mjs';
import { compile, fits, indexes, meter, minus, partition, pop, vector } from './slates.mjs';

function prefer(a, b, floorFirst) {
  if (!a) return false;
  if (!b) return true;
  if (floorFirst && a.floor !== b.floor) return a.floor > b.floor;
  if (a.total !== b.total) return a.total > b.total;
  if (a.floor !== b.floor) return a.floor > b.floor;
  if (a.leaves !== b.leaves) return a.leaves < b.leaves;
  return a.questions < b.questions;
}

/**
 * Optimize a policy over the information that can actually arrive.
 * A low-valued sibling may set the global floor. For the secondary objective,
 * re-optimize every other sibling at THAT floor, never at its own maximum.
 */
export function solve(m) {
  const budget = meter();
  const {free, full, rows, unavailable} = compile(m, budget);
  const cache = new Map();
  const options = [];
  const masses = m.worlds.map(w => w.mass);
  const wholeMass = masses.reduce((a, b) => a + b);
  const floorFirst = m.policy.objective === 'floor';

  function visit(mask, cap, left, target, collect = false) {
    const key = [mask, left, target ?? 'first', ...cap].join('.');
    if (!collect && cache.has(key)) return cache.get(key);
    const worlds = indexes(m, mask);
    const mass = worlds.reduce((sum, j) => sum + masses[j], 0);
    const first = target === null;
    const bestOf = (a, b) => prefer(a, b, first && floorFirst) ? a : b;
    let winner = null;
    for (const row of rows) {
      budget.step();
      if ((row.support & mask) !== mask || !fits(row.use, cap)) continue;
      let floor = Infinity, total = 0;
      for (const j of worlds) {
        floor = Math.min(floor, row.value[j]);
        total += masses[j] * row.value[j];
      }
      if (target !== null && floor < target) continue;
      winner = bestOf({floor, total, questions: 0, leaves: 1,
        tree: {kind: 'allocate', actions: row.ids, proofs: row.proofs, use: row.use}}, winner);
    }
    const note = (id, status, plan = null) => {
      if (collect) options.push({view: id, status, floor: plan?.floor ?? null,
        weighted: plan?.total ?? null, mean: plan ? plan.total / mass : null});
    };
    note(null, 'available', winner);
    for (const q of m.views) {
      if (!q.allowed) { note(q.id, 'forbidden'); continue; }
      if (!left) { note(q.id, 'depth'); continue; }
      const demand = vector(m, q);
      if (!fits(demand, cap)) { note(q.id, 'capacity'); continue; }
      const parts = partition(q, mask);
      if (parts.length <= 1) { note(q.id, 'constant'); continue; }
      if (parts.some(p => pop(p.cell) < m.policy.minCell)) { note(q.id, 'small-cell'); continue; }
      const remaining = minus(cap, demand);
      const branches = [];
      let total = -mass * q.cost, floor = Infinity, leaves = 0, questions = 1;
      for (const {label, cell} of parts) {
        const child = visit(cell, remaining, left - 1, first ? null : target + q.cost);
        if (!child) break;
        floor = Math.min(floor, child.floor - q.cost);
        total += child.total;
        leaves += child.leaves;
        questions += child.questions;
        branches.push({answer: label, then: child.tree});
      }
      if (branches.length !== parts.length) continue;
      const choice = {total, floor, questions, leaves, tree: {kind: 'ask', view: q.id, branches}};
      note(q.id, 'available', choice);
      winner = bestOf(choice, winner);
    }
    cache.set(key, winner);
    return winner;
  }

  const best = visit(full, free, m.policy.depth, null, true);
  const chosen = floorFirst ? visit(full, free, m.policy.depth, best.floor) : best;
  // A per-root alternative is the first pass lower bound and its witness mean.
  // Only the selected two-pass policy claims the best mean at the global floor.
  return {version: 'mg.plan/1', market: m.id, revision: m.revision,
    objective: m.policy.objective, floor: chosen.floor, weighted: chosen.total,
    mass: wholeMass, mean: chosen.total / wholeMass, leaves: chosen.leaves,
    tree: structuredClone(chosen.tree), firstPass: options, unavailable,
    search: {slates: rows.length, states: cache.size, steps: budget.steps}};
}

/** Price legal capacity bundles by complete re-solves. Policy never has a price. */
export function relief(m, items) {
  list(items, 10, 'relief', 1);
  const base = solve(m);
  const denom = m.policy.objective === 'floor' ? 1 : base.mass;
  const val = p => m.policy.objective === 'floor' ? p.floor : p.weighted;
  const changes = items.map(item => {
    requireThat(item && Object.getPrototypeOf(item) === Object.prototype &&
      Object.keys(item).length > 0, 'SHAPE', 'relief');
    const revision = structuredClone(m);
    for (const [id, amount] of Object.entries(item)) {
      const pool = revision.resources.find(x => x.id === id);
      requireThat(pool, 'POOL', id);
      uint(amount, 100000, id, 1);
      pool.units += amount;
    }
    const p = solve(revision);
    const delta = (val(p) - val(base)) / denom;
    return {increase: {...item}, delta, floor: p.floor, mean: p.mean, tree: p.tree};
  });
  return {base, changes};
}
