import { readFileSync, statSync } from 'node:fs';
import { record } from './engine/src/contract.mjs';

export function read(path) {
  const entry = statSync(path);
  if (!entry.isFile() || entry.size > 16_777_216) throw new RangeError();
  return JSON.parse(readFileSync(path, 'utf8').replace(/^\uFEFF/, ''));
}

export function input(path) {
  const data = read(path);
  // Reject accidental inclusion of pair protections in an economic-only request.
  record(data, Object.hasOwn(data, 'extra') ? ['market', 'target', 'extra'] : ['market', 'target'], 'input');
  return data;
}
