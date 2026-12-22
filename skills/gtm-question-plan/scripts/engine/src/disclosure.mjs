import { requireThat, record, uint, list, limits } from './contract.mjs';
import { compile, indexes, meter, fits, minus, vector, partition, pop } from './slates.mjs';
import { verify } from './check.mjs';

// Both partitions cover the same subproblem. Every class of b sits in one class of a.
function coarser(a, b) {
  return a.length <= b.length && b.every(s => a.some(t => (s & t) === s));
}

function insert(frontier, entry, budget) {
  // In a partial product the two partitions cover the same processed children.
  // Every remaining child can be appended to either one, independently.
  for (const old of frontier) {
    budget.step();
    if (coarser(old.cells, entry.cells)) return;
  }
  for (let i = frontier.length - 1; i >= 0; i--) {
    budget.step();
    if (coarser(entry.cells, frontier[i].cells)) frontier.splice(i, 1);
  }
  frontier.push(entry);
}

function requirements(m, target, together) {
  uint(target, limits.money * limits.actions, 'net-floor', -limits.money * (limits.actions + limits.depth));
  list(together, 12, 'together');
  const labels = m.worlds.map(w => w.id);
  const pairs = together.map(pair => {
    list(pair, 2, 'pair', 2);
    const [a, b] = pair.map(k => labels.indexOf(k));
    requireThat(a >= 0 && b >= 0 && a !== b, 'PAIR', 'together');
    return (1 << a) | (1 << b);
  });
  requireThat(new Set(pairs).size === pairs.length, 'DUPLICATE', 'together');
  return pairs;
}

/**
 * Check one proposed plan against the owner's requirements. Reconstruct the
 * transcript in each world without using the planner's masks or frontier.
 * This proves feasibility only. It cannot certify refinement minimality.
 */
export function verifyDisclosure(m, target, together, candidate) {
  record(candidate, ['plan', 'cells'], 'candidate');
  const {plan, cells} = candidate;
  const audit = verify(m, plan);
  requirements(m, target, together);
  requireThat(plan.floor >= target, 'FLOOR', 'target');
  const actual = new Map();
  m.worlds.forEach((w, i) => {
    let node = plan.tree;
    const path = [];
    while (node.kind === 'ask') {
      const answer = m.views.find(q => q.id === node.view).answers[i];
      path.push([node.view, answer]);
      node = node.branches.find(b => b.answer === answer).then;
    }
    const key = JSON.stringify(path);
    if (!actual.has(key)) actual.set(key, []);
    actual.get(key).push(w.id);
  });
  const groups = [...actual.values()];
  const canonical = xs => xs.map(x => [...x].sort().join(',')).sort().join('|');
  list(cells, groups.length, 'cells', groups.length);
  for (const cell of cells) {
    list(cell, m.worlds.length, 'cell', m.policy.minCell);
    requireThat(cell.every(id => m.worlds.some(w => w.id === id)), 'WORLD', 'cells');
  }
  requireThat(canonical(cells) === canonical(groups), 'TRANSCRIPT', 'cells');
  for (const [a, b] of together) {
    requireThat(groups.some(g => g.includes(a) && g.includes(b)), 'PROTECTION', 'together');
  }
  return audit;
}

// Find a minimum-cardinality subset that hits the disclosures of every policy.
// A policy that breaks just one member of that subset proves its necessity.
function conflict(frontier, split, pairs, names, budget) {
  let chosen = 0;
  for (let subset = 1; subset < (1 << pairs.length); subset++) {
    if (chosen && pop(subset) >= pop(chosen)) continue;
    if (split.every(d => { budget.step(); return (d & subset) !== 0; })) chosen = subset;
  }
  requireThat(chosen !== 0, 'INTERNAL', 'obstruction');
  return pairs.flatMap((p, i) => {
    if (!(chosen & (1 << i))) return [];
    const witness = frontier[split.findIndex(d => (d & chosen) === (1 << i))];
    requireThat(witness, 'INTERNAL', 'relaxation');
    return [{pair: names(p), ifRelaxed: witness.cells.map(names)}];
  });
}

/**
 * All refinement-minimal deterministic transcript partitions meeting a NET
 * floor under the actual permitted views. A witness proves feasibility only.
 * Keep this entire report in the trusted workspace, including rejected pairs.
 */
export function disclosure(m, target, together = []) {
  const budget = meter();
  const {free, full, rows} = compile(m, budget);
  const protectedPairs = requirements(m, target, together);
  const names = mask => indexes(m, mask).map(i => m.worlds[i].id);
  const memo = new Map();

  function visit(mask, remaining, depth, minimum) {
    const key = [mask, depth, minimum, ...remaining].join('.');
    if (memo.has(key)) return memo.get(key);
    const frontier = [], members = indexes(m, mask);
    memo.set(key, frontier);
    for (const row of rows) {
      budget.step();
      if ((mask & row.support) !== mask || !fits(row.use, remaining)) continue;
      if (members.some(i => row.value[i] < minimum)) continue;
      const tree = {kind: 'allocate', actions: row.ids, proofs: row.proofs, use: row.use};
      // One transcript is coarser than every possible further split.
      frontier.push({cells: [mask], tree, pay: members.map(i => [i, row.value[i]])});
      return frontier;
    }
    if (!depth) return frontier;
    for (const q of m.views) {
      budget.step();
      const use = vector(m, q);
      if (!q.allowed || !fits(use, remaining)) continue;
      const parts = partition(q, mask);
      if (parts.length < 2 || parts.some(p => pop(p.cell) < m.policy.minCell)) continue;
      const rest = minus(remaining, use);
      let current = [{cells: [], branches: [], pay: []}];
      for (const part of parts) {
        const children = visit(part.cell, rest, depth - 1, minimum + q.cost);
        if (!children.length) { current = []; break; }
        const next = [];
        for (const p of current) for (const c of children) {
          budget.step();
          insert(next, {
            cells: p.cells.concat(c.cells),
            pay: p.pay.concat(c.pay),
            branches: p.branches.concat({answer: part.label, then: c.tree})
          }, budget);
        }
        current = next;
      }
      for (const p of current) {
        insert(frontier, {
          cells: p.cells,
          pay: p.pay.map(([i, x]) => [i, x - q.cost]),
          tree: {kind: 'ask', view: q.id, branches: p.branches}
        }, budget);
      }
    }
    return frontier;
  }

  const all = visit(full, free, m.policy.depth, target);
  const kept = (cells, pair) => cells.some(c => (c & pair) === pair);
  const forced = [];
  if (all.length) {
    for (let i = 0; i < m.worlds.length; i++) for (let j = i + 1; j < m.worlds.length; j++) {
      const pair = (1 << i) | (1 << j);
      if (all.every(x => !kept(x.cells, pair))) forced.push(names(pair));
    }
  }
  const split = all.map(x => protectedPairs.reduce(
    (mask, p, i) => kept(x.cells, p) ? mask : mask | (1 << i), 0));
  const compatible = all.filter((_, i) => split[i] === 0);
  const obstruction = all.length && !compatible.length
    ? conflict(all, split, protectedPairs, names, budget) : null;
  const mass = m.worlds.reduce((sum, w) => sum + w.mass, 0);
  const candidates = compatible.map(x => {
    const floor = Math.min(...x.pay.map(([, v]) => v));
    const weighted = x.pay.reduce((sum, [i, v]) => sum + m.worlds[i].mass * v, 0);
    const plan = {
      version: 'mg.plan/1', market: m.id, revision: m.revision, objective: m.policy.objective,
      floor, weighted, mass, mean: weighted / mass, leaves: x.cells.length, tree: structuredClone(x.tree)
    };
    const candidate = {cells: x.cells.map(names), plan};
    verifyDisclosure(m, target, together, candidate);
    return candidate;
  });
  candidates.sort((a, b) => a.cells.length - b.cells.length);
  return {
    version: 'mg.disclosure/1', authority: 'none', target,
    state: !all.length ? 'INFEASIBLE' : !candidates.length ? 'PROTECTED' : 'READY',
    beforeProtection: all.length, forced, obstruction, minimum: candidates[0]?.cells.length ?? null,
    candidates, search: {states: memo.size, steps: budget.steps}
  };
}
