import { disclosure, verifyDisclosure, follow } from './engine/index.mjs';
import { record, requireThat } from './engine/src/contract.mjs';
import { input, read } from './input.mjs';

function review(m, rules) {
  record(rules, ['version', 'market', 'revision', 'netFloor', 'together'], 'rules');
  requireThat(rules.version === 'gtm.protection/1', 'VERSION', 'rules');
  requireThat(rules.market === m.id && rules.revision === m.revision, 'STALE', 'rules');
  const {netFloor, together} = rules;
  const d = disclosure(m, netFloor, together);
  // Never return the scenario table, transcripts, relaxation witnesses or an
  // unprotected fallback. Positions refer to the owner's one-based rule list.
  const conflict = (d.obstruction ?? []).map(({pair}) =>
    1 + together.findIndex(group => pair.every(id => group.includes(id))));
  const options = d.candidates.map(c => {
    verifyDisclosure(m, netFloor, together, c);
    return {first: follow(m, c.plan, []), floor: c.plan.floor, classes: c.cells.length};
  });
  return {
    state: d.state, netFloor, minimumClasses: d.minimum, options, conflict,
    forcedPairsBeforeRules: d.state === 'INFEASIBLE' ? null : d.forced.length
  };
}

try {
  const args = process.argv.slice(2);
  const demo = args.length === 1 && args[0] === '--demo';
  if (!demo && args.length !== 2) throw new TypeError();
  const {market} = input(demo ? new URL('../examples/input.json', import.meta.url) : args[0]);
  const rules = read(demo ? new URL('../examples/protection.json', import.meta.url) : args[1]);
  const result = review(market, rules);
  console.log(JSON.stringify({mode: demo ? 'synthetic' : 'local', authority: 'none', result}, null, 2));
} catch (e) {
  console.error(JSON.stringify({error: e.code || 'INPUT', usage: '--demo or input.json protection.json'}));
  process.exitCode = 2;
}
