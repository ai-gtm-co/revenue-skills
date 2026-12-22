import { readFileSync, statSync } from 'node:fs';
import { evaluate } from './engine/estimate.mjs';

function review({rows, baseline, candidate, alpha}) {
  return evaluate(rows, baseline, candidate, alpha);
}
const args = process.argv.slice(2);
try {
  if (args.length !== 1) throw new TypeError();
  const demo = args[0] === '--demo';
  const path = demo ? new URL('../examples/input.json', import.meta.url) : args[0];
  if (statSync(path).size > 16777216) throw new RangeError();
  const input = JSON.parse(readFileSync(path,'utf8').replace(/^\uFEFF/,''));
  const result = review(input);
  console.log(JSON.stringify({mode:demo?'synthetic':'local',authority:'none',result},null,2));
} catch (e) {
  console.error(JSON.stringify({error:e.code||'INPUT',usage:'--demo or input.json'}));
  process.exitCode=2;
}
