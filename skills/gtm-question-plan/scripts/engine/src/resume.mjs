import { validate, requireThat } from './contract.mjs';
import { verify, follow } from './check.mjs';
import { solve } from './solve.mjs';

/**
 * Replan after questions have actually been answered, before any allocation
 * has started. The caller certifies a stable window and the same worlds.
 * Already spent resources and costs can never be refunded by a revision.
 */
export function resume(previous, plan, replies, changed) {
  const pending = follow(previous, plan, replies);
  validate(changed);
  const requireSame = (a, b, path) => requireThat(
    a.length === b.length && a.every((x, i) => x === b[i]), 'CONTINUITY', path);
  requireThat(changed.id === previous.id && changed.revision > previous.revision,
    'STALE', 'continuation');
  requireSame(changed.worlds.map(x => x.id), previous.worlds.map(x => x.id), 'worlds');
  requireSame(changed.resources.map(x => x.id), previous.resources.map(x => x.id), 'resources');
  const spent = Object.fromEntries(previous.resources.map(x => [x.id, 0]));
  let cost = 0;
  let indices = previous.worlds.map((_, i) => i);
  const next = structuredClone(changed);
  for (const {view, answer} of replies) {
    const q = previous.views.find(x => x.id === view);
    const current = next.views.find(x => x.id === view);
    requireThat(current?.allowed, 'CONTINUITY', view);
    requireSame(current.answers, q.answers, view);
    indices = indices.filter(j => q.answers[j] === answer);
    cost += q.cost;
    for (const [k, n] of Object.entries(q.use)) spent[k] += n;
  }
  next.resources.forEach((r, i) => {
    // Require fresh capacity and the same preexisting holds. The caller
    // supplies the new total before these questions were counted.
    requireThat(r.held === previous.resources[i].held, 'CONTINUITY', r.id);
    r.held += spent[r.id];
    requireThat(r.held <= r.units, 'CAPACITY', r.id);
  });
  const limit = Math.max(next.policy.minCell, previous.policy.minCell);
  requireThat(indices.length >= limit, 'CELL', 'history');
  next.policy.minCell = limit;
  next.policy.depth = Math.max(0, Math.min(previous.policy.depth, next.policy.depth) - replies.length);
  const keep = xs => indices.map(i => xs[i]);
  next.worlds = keep(next.worlds);
  for (const a of next.actions) a.value = keep(a.value);
  for (const q of next.views) q.answers = keep(q.answers);
  const policy = solve(next);
  const checked = verify(next, policy);
  return {previous: pending, cost, spent, market: next, plan: policy,
    first: follow(next, policy, []), outcomes: checked.outcomes.map(x => x - cost),
    floor: policy.floor - cost, weighted: policy.weighted - cost * policy.mass,
    mean: (policy.weighted - cost * policy.mass) / policy.mass};
}
