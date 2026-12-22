import {limits, record, uint, requireThat} from './contract.mjs'
import {solve} from './solve.mjs'
import {verify} from './check.mjs'

const answers = ['yes','no','silence']
function validateTiming(s) {
  record(s,['version','unit','now','delay','questionFee','disclose','standby','priority','extension','mass'],'timing')
  requireThat(s.version==='mg.timing/1' && s.unit==='USD-cent','VERSION','timing')
  record(s.mass,answers,'mass')
  for (const answer of answers) uint(s.mass[answer],10000,'mass',1)
  uint(s.now,1000000,'now')
  uint(s.delay,100000,'delay',1)
  uint(s.questionFee,limits.money,'questionFee')
  requireThat(typeof s.disclose==='boolean','AUTHORITY','disclose')
  for (const k of ['standby','priority']) {
    record(s[k],['value','until','allowed'],k)
    uint(s[k].value,limits.money,k,1)
    uint(s[k].until,1000000,k)
    requireThat(typeof s[k].allowed==='boolean','AUTHORITY',k)
  }
  const x=s.extension
  record(x,['fee','minutes','until','allowed'],'extension')
  requireThat(typeof x.allowed==='boolean','AUTHORITY','extension')
  uint(x.fee,limits.money,'extension.fee')
  uint(x.minutes,100000,'extension.minutes')
  uint(x.until,1000000,'extension.until',s.standby.until+1)
}

// Condition on what the host can learn by the decision minute. Each leaf
// has one mutually exclusive crew choice and the option of doing nothing.
function allocation(s, minute, deadline, answer) {
  const m={
    version:'mg.exchange/1',id:'one-shift',revision:1,worlds:[{id:'known',mass:1}],
    policy:{objective:'floor',depth:0,minCell:1},resources:[{id:'crew',units:1,held:0}],
    proofs:[],views:[],
    actions:['standby','priority'].map(k=>({
      id:k,account:k,group:'shift',agent:'desk',requires:[],use:{crew:1},allowed:s[k].allowed,
      value:[(k==='standby' ? minute<deadline : answer==='yes' && minute<s.priority.until)
        ? s[k].value : null]
    }))
  }
  const plan=solve(m)
  const {outcomes}=verify(m,plan)
  return {draft:plan.tree.actions[0]??null,value:outcomes[0]}
}

export function timing(s) {
  validateTiming(s)
  const mass=answers.reduce((n,k)=>n+s.mass[k],0)
  function compare(mode) {
    const extend=mode==='preserve'
    const ask=mode==='ask' || extend
    const x=s.extension
    if (ask && !s.disclose) return {mode,blocked:'DISCLOSURE'}
    if (extend && (!s.standby.allowed || !x.allowed)) return {mode,blocked:'EXTENSION_FORBIDDEN'}
    if (extend && s.now+x.minutes>=s.standby.until) return {mode,blocked:'EXTENSION_LATE'}
    const minute=s.now+(mode==='act'?0:s.delay)+(extend?x.minutes:0)
    const due=extend?x.until:s.standby.until
    const fee=(ask?s.questionFee:0)+(extend?x.fee:0)
    const branches=(ask?answers:['unobserved']).map(answer=>{
      const {draft,value}=allocation(s,minute,due,answer)
      return {answer,draft,net:value-fee,mass:ask?s.mass[answer]:mass}
    })
    const weighted=branches.reduce((n,b)=>n+b.net*b.mass,0)
    return {mode,blocked:null,minute,fee,standbyOpen:minute<due && s.standby.allowed,
      late:ask && minute>=s.priority.until,branches,
      weighted,floor:Math.min(...branches.map(b=>b.net))}
  }
  const rows=['act','ask','preserve','wait'].map(compare)
  // Exact integer comparisons. Equal objectives keep the earlier, simpler alternative.
  const open=rows.filter(r=>r.blocked===null)
  const best=(field)=>open.reduce((a,b)=>b[field]>a[field]?b:a).mode
  return {version:'mg.timing-table/1',authority:'none',unit:s.unit,mass,
    highestMean:best('weighted'),highestFloor:best('floor'),rows}
}
