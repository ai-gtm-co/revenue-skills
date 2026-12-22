import { validate, requireThat, limits } from './contract.mjs';

export const fits = (a, b) => a.every((v, i) => v <= b[i]);
export const plus = (a, b) => a.map((v, i) => v + b[i]);
export const minus = (a, b) => a.map((v, i) => v - b[i]);
export const pop = mask => {
  let n = 0;
  while (mask) { n++; mask &= mask - 1; }
  return n;
};
export const indexes = (market, mask) => market.worlds.flatMap((_, i) => mask & (1 << i) ? [i] : []);
export const vector = (market, x) => market.resources.map(r => x.use[r.id] ?? 0);
export function meter() {
  let n = 0;
  return {
    get steps() { return n; },
    step(k = 1) { requireThat((n += k) <= limits.steps, 'LIMIT', 'search'); }
  };
}

/** No projection may spend a held unit. Count a shared prerequisite only once. */
export function compile(m, budget = meter()) {
  validate(m);
  const free = m.resources.map(r => r.units - r.held);
  const full = (1 << m.worlds.length) - 1;
  const proof = new Map(m.proofs.map(p => [p.id, p]));
  const rows = [];
  const unavailable = [];
  const actions = [];
  for (const a of m.actions) {
    const p = a.requires.find(k => !proof.get(k).allowed);
    if (!a.allowed) unavailable.push({id: a.id, rule: 'action'});
    else if (p) unavailable.push({id: a.id, rule: 'proof', proof: p});
    else actions.push(a);
  }
  const groups = new Set();
  function extend(at, row) {
    rows.push(row);
    for (let i = at; i < actions.length; i++) {
      const a = actions[i];
      if (groups.has(a.group)) continue;
      budget.step();
      const proofs = a.requires.filter(k => !row.proofs.includes(k));
      let use = plus(row.use, vector(m, a));
      for (const p of proofs) use = plus(use, vector(m, proof.get(p)));
      if (!fits(use, free)) continue;
      let support = row.support;
      const value = a.value.map((v, j) => {
        if (v === null) support &= ~(1 << j);
        return v === null ? 0 : row.value[j] + v;
      });
      if (!support) continue;
      groups.add(a.group);
      extend(i + 1, {ids: row.ids.concat(a.id), proofs: row.proofs.concat(proofs),
        use, value, support});
      groups.delete(a.group);
    }
  }
  extend(0, {ids: [], proofs: [], use: free.map(() => 0), value: m.worlds.map(() => 0), support: full});
  return {free, full, rows, unavailable};
}

export function partition(q, mask) {
  const parts = new Map();
  q.answers.forEach((label, i) => {
    if (mask & (1 << i)) parts.set(label, (parts.get(label) ?? 0) | (1 << i));
  });
  return [...parts].map(([label, cell]) => ({label, cell}));
}
