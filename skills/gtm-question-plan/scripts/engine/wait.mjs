import {readFileSync,statSync} from 'node:fs'
import {ask01} from './src/question-policy.mjs'
import {fromApproval,waitReview} from './index.mjs'

const read=file=>{
  if(statSync(file).size>100000)throw Error()
  const raw=new TextDecoder('utf8',{fatal:true}).decode(readFileSync(file))
  const parsed=JSON.parse(raw), stack=[]
  for(const m of raw.matchAll(/("(?:[^"\\]|\\.)*")\s*(:?)|[{}]/g)){
    if(m[0]==='{')stack.push(new Set())
    else if(m[0]==='}')stack.pop()
    else if(m[2]){
      const key=JSON.parse(m[1])
      if(stack.at(-1).has(key))throw Error()
      stack.at(-1).add(key)
    }
  }
  return parsed
}
const money=c=>c===null?'withheld':'USD '+(c/100).toFixed(2)
const rate=point=>{
  const r=point.threshold
  if(!point.can_flip)return 'No rate clears the value and floor rules'
  const percent=100*r.numerator/r.denominator
  return 'Yes must exceed '+r.numerator+'/'+r.denominator+' (about '+percent.toFixed(2)+'%)'
}
try{
  const args=process.argv.slice(2), json=args.at(-1)==='--json'
  if(json)args.pop()
  if(!([1,3].includes(args.length)) || args.length===3 && args[1]!=='--approval')throw Error()
  const config=args[0]==='--demo'?{policy:ask01(6,true),permissions:{atUse:true,atReply:true}}:read(args[0])
  if(Object.keys(config).sort().join(',')!=='permissions,policy')throw Error()
  const input=args.length===3?fromApproval(config.policy,read(args[2])):config.policy
  const x=waitReview(input,config.permissions), p=x.selected
  if(json)console.log(JSON.stringify(x,null,2))
  else{
    console.log('Longest wait at these weights   '+(x.weighted?x.last_wait===null?'none':x.last_wait+' min':'weights unavailable'))
    console.log('Worst loss at '+p.delay+' min   '+money(p.worst_loss)+' vs '+money(p.immediate)+' now')
    console.log(p.choice+'   '+rate(p)+'. Ties keep the immediate choice.')
    for(const r of x.periods){
      console.log('Wait '+r.delay+(r.through===100000?'+':'–'+r.through)+' min   '+r.choice+
        '   Floor '+money(r.guaranteed)+'   '+rate(r))
    }
    console.log('Internal comparison only. Recheck permission and terms on reply. No question was sent.')
  }
  if(p.choice==='HOLD'||p.due===null)process.exitCode=3
}catch{
  console.error('Use node wait.mjs --demo or node wait.mjs policy.json [--approval desk.json] [--json]. Check rights, ticks, values and expiry.')
  process.exitCode=2
}
