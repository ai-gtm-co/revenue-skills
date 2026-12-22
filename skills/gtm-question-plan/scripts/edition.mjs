/** A short-lived local adapter over one reviewed file. A checksum identifies
 * the approved bytes. It supplies no identity or storage protection. */
import { openSync, closeSync, fstatSync, readSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { performance } from 'node:perf_hooks';

const limit = 8 * 1024 * 1024;

function requireInput(value) {
  if (!value) throw new TypeError('Unavailable edition');
}

function load(path) {
  const fd = openSync(path, 'r');
  try {
    const stat = fstatSync(fd);
    requireInput(stat.isFile() && stat.size > 0 && stat.size <= limit);
    const bytes = Buffer.alloc(stat.size);
    let offset = 0;
    while (offset < bytes.length) {
      const n = readSync(fd, bytes, offset, bytes.length - offset, null);
      requireInput(n > 0);
      offset += n;
    }
    requireInput(fstatSync(fd).size === bytes.length);
    return {bytes, pin: createHash('sha256').update(bytes).digest('hex')};
  } finally { closeSync(fd); }
}

export function decodeEdition(path) {
  const {bytes, pin} = load(path);
  const text = new TextDecoder('utf-8', {fatal: true}).decode(bytes);
  const document = JSON.parse(text, (_, x) => {
    if (typeof x === 'number') requireInput(Number.isFinite(x) && (!Number.isInteger(x) || Number.isSafeInteger(x)));
    return x;
  });
  // JSON.parse has checked the grammar. Reject repeated keys, including
  // different escaped spellings of the same key. Colons outside a string
  // can only follow property names in valid JSON.
  const stack = [];
  for (const m of text.matchAll(/("(?:[^"\\]|\\.)*")\s*(:?)|[{}]/g)) {
    if (m[0] === '{') stack.push(new Set());
    else if (m[0] === '}') stack.pop();
    else if (m[2]) {
      const key = JSON.parse(m[1]);
      requireInput(!stack.at(-1).has(key));
      stack.at(-1).add(key);
    }
  }
  return {pin, document};
}

export function issue(path, expected, factory, options={}) {
  const {now=()=>performance.now(), calls=24, ttlMs=600_000} = options;
  requireInput(Number.isSafeInteger(calls) && calls >= 1 && calls <= 64);
  requireInput(Number.isSafeInteger(ttlMs) && ttlMs >= 1 && ttlMs <= 3_600_000);
  const {pin, document} = decodeEdition(path);
  requireInput(pin === expected);
  const owned = factory(document);
  let revoked = false, remaining = calls, previous = now();
  const until = previous + ttlMs;
  function close() {
    if (revoked) return;
    revoked = true;
    owned.close?.();
  }
  function check() {
    try {
      requireInput(!revoked);
      const t = now();
      requireInput(Number.isFinite(t) && previous <= t && t < until);
      previous = t;
      requireInput(load(path).pin === pin);
    } catch {
      close();
      throw new Error('Review required');
    }
  }
  function invoke(request) {
    check();
    if (remaining <= 0) { close(); throw new Error('Review required'); }
    remaining--;
    try {
      const result = owned.invoke(structuredClone(request));
      requireInput(result && typeof result === 'object' && !Array.isArray(result) &&
                   typeof result.then !== 'function');
      return structuredClone({...result, authority: 'none'});
    } finally {
      check();
      if (!remaining) close();
    }
  }
  return Object.freeze({tools: structuredClone(owned.tools), invoke, close});
}

/** Local CLI helper. Only inspect prints the owner-visible preview. Tool
 * selection, path and expected edition are launcher settings, never RPC args. */
export async function launch(argv, factory, serve) {
  const [op, path, expected] = argv;
  if (op === 'inspect' && argv.length === 2) {
    const {pin, document} = decodeEdition(path);
    const owned = factory(document);
    try {
      const preview = Object.fromEntries(owned.tools.map(tool => [tool.name,
        owned.invoke({name: tool.name, arguments: {}})]));
      console.log(JSON.stringify({pin, authority:'none', preview}, null, 2));
    } finally { owned.close?.(); }
    return;
  }
  requireInput(op === 'serve' && argv.length === 3);
  const bound = issue(path, expected, factory);
  try { await serve(bound); }
  finally { bound.close(); }
}
