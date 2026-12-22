import { input } from './input.mjs';
import { solve, verify, distinctions, relief, follow } from './engine/index.mjs';

function review({market, target, extra}) {
  const policy = solve(market);
  const check = verify(market,policy);
  const info = distinctions(market,target);
  return {first: follow(market,policy,[]), floor:policy.floor, mean:policy.mean,
    tree: policy.tree, withoutQuestion: policy.firstPass[0], comparison: policy.firstPass,
    check, information: {status: info.status, minimumCells:info.lowerBound,
      example:info.cells, obstructionCount:info.obstructions.length, witnesses:info.obstructions.slice(0,4)},
    resources: extra ? relief(market,extra).changes : []};
}
const args = process.argv.slice(2);
try {
  if (args.length !== 1) throw new TypeError();
  const demo = args[0] === '--demo';
  const path = demo ? new URL('../examples/input.json', import.meta.url) : args[0];
  const result = review(input(path));
  console.log(JSON.stringify({mode:demo?'synthetic':'local',authority:'none',result},null,2));
} catch (e) {
  console.error(JSON.stringify({error:e.code||'INPUT',usage:'--demo or input.json'}));
  process.exitCode=2;
}
