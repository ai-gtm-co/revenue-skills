import { validate, record, list, requireThat } from './contract.mjs';

/** Independent interpreter. No search tables, bitmasks or cached valuations. */
export function verify(m, plan) {
  validate(m);
  requireThat(plan?.version === 'mg.plan/1' && plan.market === m.id &&
    plan.revision === m.revision && plan.objective === m.policy.objective, 'STALE', 'plan');
  const n = m.worlds.length, outcomes = Array(n).fill(null);
  const peak = Object.fromEntries(m.resources.map(r => [r.id, 0]));
  let leaves = 0;
  function spend(cap, item) {
    requireThat(item?.allowed === true, 'FORBIDDEN', item?.id || 'unknown');
    const next = {...cap};
    for (const [id, units] of Object.entries(item.use)) {
      next[id] -= units;
      requireThat(next[id] >= 0, 'CAPACITY', id);
    }
    return next;
  }
  const same = (a, b) => a.length === b.length && new Set(a).size === a.length &&
    b.every(x => a.includes(x));
  function walk(node, possible, stock, cost, depth) {
    if (node?.kind === 'ask') {
      record(node, ['kind', 'view', 'branches'], 'question');
      requireThat(depth < m.policy.depth, 'DEPTH', node.view);
      const q = m.views.find(x => x.id === node.view);
      const rest = spend(stock, q);
      const labels = [...new Set(possible.map(i => q.answers[i]))];
      list(node.branches, n, 'branches', 2);
      requireThat(same(node.branches.map(b => b?.answer), labels), 'PARTITION', node.view);
      for (const b of node.branches) {
        record(b, ['answer', 'then'], node.view);
        const child = possible.filter(i => q.answers[i] === b.answer);
        requireThat(child.length >= m.policy.minCell, 'CELL', node.view);
        walk(b.then, child, rest, cost + q.cost, depth + 1);
      }
      return;
    }
    record(node, ['kind', 'actions', 'proofs', 'use'], 'allocation');
    requireThat(node.kind === 'allocate', 'NODE', 'allocation');
    list(node.actions, m.actions.length, 'actions');
    list(node.proofs, m.proofs.length, 'proofs');
    list(node.use, m.resources.length, 'use', m.resources.length);
    const actions = node.actions.map(id => m.actions.find(a => a.id === id));
    requireThat(actions.every(Boolean) && new Set(actions.map(x => x.group)).size === actions.length,
      'GROUP', 'allocation');
    const proofs = [...new Set(actions.flatMap(a => a.requires))];
    requireThat(same(node.proofs, proofs), 'PROOFS', 'allocation');
    let cap = stock;
    for (const a of actions) cap = spend(cap, a);
    for (const id of proofs) cap = spend(cap, m.proofs.find(p => p.id === id));
    m.resources.forEach((r, i) => {
      requireThat(stock[r.id] - cap[r.id] === node.use[i], 'RESOURCE', r.id);
      peak[r.id] = Math.max(peak[r.id], r.units - r.held - cap[r.id]);
    });
    for (const i of possible) {
      // An empty, free allocation must serialize and replay with the same zero.
      let value = 0 - cost;
      for (const a of actions) {
        requireThat(a.value[i] !== null, 'IMPOSSIBLE', a.id);
        value += a.value[i];
      }
      outcomes[i] = value;
    }
    leaves++;
  }
  walk(plan.tree, m.worlds.map((_, i) => i),
    Object.fromEntries(m.resources.map(r => [r.id, r.units - r.held])), 0, 0);
  const total = outcomes.reduce((sum, v, i) => sum + v * m.worlds[i].mass, 0);
  const mass = m.worlds.reduce((sum, w) => sum + w.mass, 0);
  requireThat(outcomes.every(Number.isSafeInteger) && Math.min(...outcomes) === plan.floor &&
    plan.weighted === total && plan.mass === mass && plan.mean === total / mass &&
    plan.leaves === leaves, 'SCORE', 'plan');
  return {valid: true, peak, outcomes};
}

/** Trusted operator only. A returned draft never grants dispatch authority. */
export function follow(m, plan, answers) {
  verify(m, plan);
  list(answers, m.policy.depth, 'answers');
  let node = plan.tree;
  for (const a of answers) {
    record(a, ['view', 'answer'], 'answer');
    requireThat(node.kind === 'ask' && node.view === a.view, 'ORDER', a.view);
    node = node.branches.find(b => b.answer === a.answer)?.then;
    requireThat(node, 'UNEXPECTED', a.view);
  }
  return node.kind === 'ask'
    ? {state: 'WAIT', view: node.view}
    : {state: 'DRAFT', actions: node.actions.slice()};
}
