/** The trusted operator authors the entire market. Agents can only point into it. */
export class InvalidMarket extends Error {
  constructor(code, field) {
    super(`${code} · ${field}`);
    this.name = 'InvalidMarket';
    this.code = code;
    this.field = field;
  }
}
export function requireThat(ok, code, path) {
  if (!ok) throw new InvalidMarket(code, path);
}
export function record(x, fields, path) {
  const ok = x && Object.getPrototypeOf(x) === Object.prototype;
  requireThat(ok && Object.keys(x).length === fields.length &&
    fields.every(f => Object.hasOwn(x, f)), 'SHAPE', path);
}
export function uint(x, max, path, min = 0) {
  requireThat(Number.isSafeInteger(x) && x >= min && x <= max, 'INTEGER', path);
}
export function list(xs, max, path, min = 0) {
  requireThat(Array.isArray(xs) && xs.length >= min && xs.length <= max &&
    Object.keys(xs).length === xs.length && Array.from(xs).every(x => x !== undefined),
  'LENGTH', path);
}
export function id(x, path) {
  requireThat(typeof x === 'string' && /^[a-z][a-z0-9_-]{0,39}$/.test(x) &&
    !Object.hasOwn(Object.prototype, x) && x !== 'prototype', 'ID', path);
}
function unique(xs, path) {
  requireThat(new Set(xs).size === xs.length, 'DUPLICATE', path);
}
export const limits = Object.freeze({
  worlds: 12, resources: 10, actions: 16, proofs: 16, views: 8,
  depth: 3, steps: 5_000_000, money: 1_000_000, units: 100_000
});

/** Integer objective and integer masses. 16 × 10^6 × 12 × 10^4 < 2^53. */
export function validate(m) {
  record(m, ['version', 'id', 'revision', 'worlds', 'resources', 'proofs', 'actions', 'views', 'policy'], 'market');
  requireThat(m.version === 'mg.exchange/1', 'VERSION', 'version');
  id(m.id, 'id');
  uint(m.revision, 1_000_000_000, 'revision', 1);
  for (const k of ['worlds', 'resources', 'proofs', 'actions', 'views']) {
    list(m[k], limits[k], k, k === 'worlds' || k === 'resources' ? 1 : 0);
    for (const row of m[k]) id(row?.id, k);
    unique(m[k].map(row => row.id), k);
  }
  unique([...m.proofs, ...m.actions, ...m.views].map(row => row.id), 'entities');
  const n = m.worlds.length;
  const r = m.resources.map(x => x.id);
  for (const w of m.worlds) {
    record(w, ['id', 'mass'], w.id);
    uint(w.mass, 10_000, w.id, 1);
  }
  for (const pool of m.resources) {
    record(pool, ['id', 'units', 'held'], pool.id);
    uint(pool.units, limits.units, pool.id);
    uint(pool.held, pool.units, pool.id);
  }
  const checkUse = item => {
    requireThat(typeof item.allowed === 'boolean', 'AUTHORITY', item.id);
    requireThat(item.use && Object.getPrototypeOf(item.use) === Object.prototype, 'USE', item.id);
    for (const [name, units] of Object.entries(item.use)) {
      requireThat(r.includes(name), 'POOL', item.id);
      uint(units, limits.units, item.id, 1);
    }
  };
  for (const p of m.proofs) {
    record(p, ['id', 'allowed', 'use'], p.id);
    checkUse(p);
  }
  const ps = new Set(m.proofs.map(x => x.id));
  for (const a of m.actions) {
    record(a, ['id', 'account', 'agent', 'group', 'allowed', 'use', 'requires', 'value'], a.id);
    checkUse(a);
    for (const k of ['account', 'agent', 'group']) id(a[k], k);
    list(a.requires, limits.proofs, a.id);
    unique(a.requires, a.id);
    for (const p of a.requires) requireThat(ps.has(p), 'MISSING_PROOF', a.id);
    list(a.value, n, a.id, n);
    for (const v of a.value) if (v !== null) uint(v, limits.money, a.id, -limits.money);
  }
  for (const q of m.views) {
    record(q, ['id', 'allowed', 'use', 'cost', 'answers'], q.id);
    checkUse(q);
    uint(q.cost, limits.money, q.id);
    list(q.answers, n, q.id, n);
    for (const answer of q.answers) id(answer, q.id);
  }
  record(m.policy, ['objective', 'minCell', 'depth'], 'policy');
  requireThat(['floor', 'mean'].includes(m.policy.objective), 'OBJECTIVE', 'policy');
  uint(m.policy.minCell, n, 'minCell', 1);
  uint(m.policy.depth, limits.depth, 'depth');
  return m;
}

/** The proposal language has no location for a score, address, tool, or credential. */
export function nominate(m, agent, packet) {
  validate(m);
  id(agent, 'agent');
  record(packet, ['market', 'revision', 'candidates'], 'nomination');
  requireThat(packet.market === m.id && packet.revision === m.revision, 'STALE', 'nomination');
  list(packet.candidates, limits.actions, 'candidates');
  unique(packet.candidates, 'candidates');
  return packet.candidates.map(key => {
    const a = m.actions.find(a => a.id === key);
    requireThat(a && a.agent === agent, 'OWNER', 'candidates');
    return {id: key, state: a.allowed && a.requires.every(k => m.proofs.find(p => p.id === k).allowed)
      ? 'consider' : 'withheld'};
  });
}
