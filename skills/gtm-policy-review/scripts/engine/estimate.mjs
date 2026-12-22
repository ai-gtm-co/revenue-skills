/** A fixed-look experiment has one draw per independently randomized cluster. */
export class InvalidLog extends Error {
  constructor(code) { super(code); this.code = code; }
}
export function check(ok, code) { if (!ok) throw new InvalidLog(code); }
export function unit(x) {return typeof x === 'number' && x >= 0 && x <= 1;}
export function name(x) { return typeof x === 'string' && /^[a-z][a-z0-9_-]{0,62}$/.test(x); }
function sum(v) { return v.reduce((x, y) => x + y, 0); }
function mean(v) { return sum(v) / v.length; }

function validate(rows, arms, alpha) {
  check(Array.isArray(rows) && rows.length >= 2 && rows.length <= 1000000, 'SIZE');
  check(arms.every(name) && arms[0] !== arms[1], 'ARM');
  check(Number.isFinite(alpha) && alpha >= 1e-9 && alpha < 1, 'ALPHA');
  const seen = new Set();
  for (const r of rows) {
    check(name(r?.cluster) && !seen.has(r.cluster), 'CLUSTER');
    seen.add(r.cluster);
    check(r.design === 'randomized-cluster' && r.frozen === true, 'DESIGN');
    check(r.p && Object.getPrototypeOf(r.p) === Object.prototype && r.mu &&
          Object.getPrototypeOf(r.mu) === Object.prototype, 'LOG');
    const ps = Object.values(r.p);
    check(ps.length <= 32 && ps.every(unit) && Object.keys(r.p).every(name) &&
      Math.abs(sum(ps) - 1) < 1e-10, 'PROPENSITY');
    check(name(r.arm) && Object.hasOwn(r.p, r.arm) && r.p[r.arm] > 0, 'ASSIGNMENT');
    check(arms.every(k => Object.hasOwn(r.p, k) && Object.hasOwn(r.mu, k) && unit(r.mu[k])), 'MISSING');
    check(unit(r.outcome) || r.outcome === null, 'OUTCOME');
  }
}

function estimateArm(rows, k) {
  let sw = 0, sw2 = 0, s = 0, direct = 0, delta = 0, hits = 0;
  for (const r of rows) {
    const pred = r.mu[k];
    direct += pred;
    if (r.arm !== k) continue;
    const weight = 1 / r.p[k];
    sw += weight;
    sw2 += weight * weight;
    s += weight * r.outcome;
    delta += weight * (r.outcome - pred);
    hits++;
  }
  return {arm: k, hits, ess: sw2 ? sw * sw / sw2 : 0, dm: direct / rows.length,
    ips: s / rows.length, snips: sw ? s / sw : null, dr: (direct + delta) / rows.length};
}

/** The confidence interval targets the mean effect over these clusters, under
 * independent randomization, bounded potential outcomes and fixed predictions.
 * No clipping, extrapolation, silent complete-case analysis or optional peeking.
 */
export function evaluate(rows, baseline, candidate, alpha = .05) {
  const arms = [baseline, candidate];
  validate(rows, arms, alpha);
  let missing = 0, unsupported = 0, tiny = 0;
  for (const r of rows) {
    if (arms.some(k => r.p[k] === 0)) unsupported++;
    else if (arms.some(k => r.p[k] < 1e-6)) tiny++;
    if (r.outcome === null) missing++;
  }
  const audit = {clusters: rows.length, missing, unsupported, tiny, alpha};
  if (unsupported || missing || tiny) return {state: 'ABSTAIN', audit, effect: null};
  let span2 = 0;
  const paired = rows.map(r => {
    const pc = r.p[candidate], pb = r.p[baseline];
    const mc = r.mu[candidate], mb = r.mu[baseline];
    const low = Math.min(-mc / pc, -(1 - mb) / pb);
    const high = Math.max((1 - mc) / pc, mb / pb);
    span2 += (high - low) ** 2;
    return mc - mb + (r.arm === candidate ? (r.outcome - mc) / pc :
      r.arm === baseline ? -(r.outcome - mb) / pb : 0);
  });
  const n = rows.length;
  const effect = mean(paired);
  const radius = Math.sqrt(.5 * Math.log(2 / alpha) * span2) / n;
  const descriptiveSE = Math.sqrt(sum(paired.map(x => (x - effect) ** 2)) / (n * (n - 1)));
  const current = estimateArm(rows, baseline);
  const next = estimateArm(rows, candidate);
  const state = !current.hits || !next.hits ? 'NO_REALIZED_ARM' :
    effect - radius > 1 || effect + radius < -1 ? 'CHECK_DESIGN' : 'ESTIMATE';
  return {state, audit, current, next, effect, descriptiveSE, radius,
    interval: [effect - radius, effect + radius]};
}
