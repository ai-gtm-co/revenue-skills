import {decodeEdition} from './edition.mjs'

function need(v) {if (!v) throw new TypeError()}
function fields(x,keys) {
  const expected=keys.split(' ')
  need(x && Object.getPrototypeOf(x)===Object.prototype &&
    Object.keys(x).length===expected.length && expected.every(k=>Object.hasOwn(x,k)))
}
function id(x) {need(typeof x==='string' && /^[a-z][a-z0-9_-]{0,47}$/.test(x))}
function tick(x,min=0) {need(Number.isSafeInteger(x) && x>=min && x<=1000000000)}

function review(x) {
  fields(x,'schema now allowed scope policy current_revision max_age queued permit evidence')
  need(x.schema==='queued-review/1' && typeof x.allowed==='boolean')
  if (!x.allowed) return {schema:'queue-check/1',state:'HOLD',reason:'SCOPE',evidence:[],
    handoff:'Request a permitted view from the policy owner.'}
  const g=x.permit, q=x.queued
  fields(q,'scope policy revision id')
  fields(g,'id scope issued until active operation')
  for (const v of [x.scope,x.policy,q.id,q.scope,q.policy,g.id,g.scope]) id(v)
  tick(x.now)
  tick(x.max_age,1)
  tick(g.issued)
  tick(g.until,g.issued+1)
  tick(x.current_revision,1)
  tick(q.revision,1)
  need(typeof g.active==='boolean' && g.operation==='preview')
  need(Array.isArray(x.evidence) && x.evidence.length<=256)
  const ids=new Set(), times=new Set()
  for (const row of x.evidence) {
    fields(row,'id at disposition')
    id(row.id)
    tick(row.at)
    need(!ids.has(row.id) && !times.has(row.at) && ['supported','withdrawn','unknown'].includes(row.disposition))
    ids.add(row.id)
    times.add(row.at)
  }
  if (x.scope!==q.scope || x.scope!==g.scope) return {schema:'queue-check/1',state:'HOLD',reason:'SCOPE',
    evidence:[],handoff:'Request a permitted view from the policy owner.'}
  const latest=x.evidence.filter(v=>v.at<=x.now).sort((a,b)=>b.at-a.at)[0]
  const failures=[]
  if (!g.active) failures.push('REVOKED')
  if (x.now<g.issued || x.now>=g.until) failures.push('OUTSIDE_PERMIT')
  if (q.policy!==x.policy) failures.push('POLICY')
  if (q.revision!==x.current_revision) failures.push('PAYLOAD')
  if (!latest || latest.disposition!=='supported' || x.now-latest.at>=x.max_age) failures.push('EVIDENCE')
  return {schema:'queue-check/1',state:failures.length?'HOLD':'REVIEW',reason:failures[0]??'CURRENT',
    failures,evidence:failures.includes('EVIDENCE')?[]:[latest.id],earliest_acceptable:Math.max(0,x.now-x.max_age+1),
    newest_acceptable:failures.includes('EVIDENCE')?null:latest.at,
    handoff:failures.length?'Pause the draft. Ask the owner for fresh evidence and a new review.':
      'Return to the authorized host for a transactional recheck. This report cannot grant permission.'}
}

const args=process.argv.slice(2)
try {
  if (args.length!==1) throw new TypeError()
  const demo=args[0]==='--demo'
  const file=demo?new URL('../examples/review.json',import.meta.url):args[0]
  const result=review(decodeEdition(file).document)
  console.log(JSON.stringify({mode:demo?'synthetic':'local',authority:'none',result},null,2))
} catch {
  console.error(JSON.stringify({error:'Invalid local review input'}))
  process.exitCode=2
}
