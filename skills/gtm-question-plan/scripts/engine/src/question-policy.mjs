/** One draft-only B clarification, with the unrelated bench contribution omitted. */
import {record,requireThat,uint,limits} from './contract.mjs'
import {timing} from './timing.mjs'

const question=Object.freeze({request:'B',recipient:'permitted-site-reviewer',
  text:'Can the site accept the two-hour access window in the service addendum?',
  right:'one-internal-clarification',op:'draft-only'})

export function ask01(now,rights){
  return {version:'question-policy/1',unit:'USD-cent',now,rights,current:true,canReview:true,
    minimum:105000,fee:5000,delay:2,mass:{yes:2,no:1,silence:1},
    standard:{value:110000,until:12},premium:{value:160000,until:14}}
}

function check(x){
  record(x,['version','unit','now','rights','current','canReview','minimum','fee','delay','mass',
    'standard','premium'],'question')
  requireThat(x.version==='question-policy/1' && x.unit==='USD-cent','VERSION','question')
  for(const k of ['rights','current','canReview'])requireThat(typeof x[k]==='boolean','RIGHT','question')
  requireThat(x.mass===null || (x.mass && typeof x.mass==='object'),'WEIGHTS','mass')
  uint(x.minimum,limits.money,'minimum')
  for(const k of ['standard','premium']){
    record(x[k],['value','until'],k)
    uint(x[k].until,999999,k)
  }
}

function fraction(n,d){
  if(!d)return null
  let a=Math.abs(n),b=d
  while(b)[a,b]=[b,a%b]
  return {numerator:n/a,denominator:d/a}
}

/** The caller owns the current permission check. The optional weights describe a hypothetical scenario. */
export function questionPolicy(x){
  check(x)
  const permitted=x.rights && x.current && x.canReview
  // Without masses only the individual branches and break-even are meaningful. Suppress weighted results.
  const masses=x.mass??{yes:1,no:1,silence:1}
  const table=timing({version:'mg.timing/1',unit:x.unit,now:x.now,delay:x.delay,questionFee:x.fee,
    disclose:permitted,mass:masses,standby:{...x.standard,allowed:x.current},
    priority:{...x.premium,allowed:x.canReview},
    extension:{allowed:false,minutes:0,fee:0,until:x.standard.until+1}})
  const [instant,ask]=table.rows
  const immediate=instant.floor, fallback=immediate?'B1_NOW':'DECLINE'
  const result={version:'question-comparison/1',unit:x.unit,authority:'none',external_actions:0,
    immediate_minor:immediate,fallback,mean_with_minimum:fallback,maximin:fallback,
    due:null,net_if_asked:null,mean_minor:null,floor_minor:null,strict_yes_above:null,question:null,
    assumed_weights:false}
  if(!permitted)return result
  const [yes,no,silent]=ask.branches.map(row=>row.net)
  requireThat(no===silent && yes>=no,'BRANCH','question')
  const beats= x.mass!==null && ask.weighted>instant.weighted
  const choose=beats && ask.floor>=x.minimum && ask.minute<x.premium.until
  return {...result,due:ask.minute,net_if_asked:[yes,no,silent],floor_minor:ask.floor,
    mean_minor:x.mass===null?null:fraction(ask.weighted,table.mass),
    strict_yes_above:fraction(immediate-no,yes-no),assumed_weights:x.mass!==null,
    mean_with_minimum:choose?'DRAFT_QUESTION':fallback,question:choose?{...question}:null}
}

/** This is the only permitted recipient view. No prices, explanations, other routes or trial likelihoods. */
export function recipient(x){
  try{
    const item=questionPolicy(x).question
    return item?{code:'DRAFT',...item}:{code:'NO_QUESTION'}
  }catch{return {code:'NO_QUESTION'}}
}

/** Local readback illustration. A fresh terms review and a new explicit yes are separate requirements. */
export function response(x,reply){
  const none={code:'NO_PROPOSAL',authority:'none'}
  if(!x.rights || !x.current || !x.canReview)return none
  const policy=questionPolicy(x)
  if(!policy.question)return none
  record(reply,['at','answer','fresh','currentRight'],'reply')
  uint(reply.at,1000000,'at')
  requireThat(['yes','no','silence'].includes(reply.answer) && typeof reply.fresh==='boolean' &&
              typeof reply.currentRight==='boolean','ANSWER','reply')
  if(!reply.currentRight || reply.at!==policy.due)return none
  if(reply.answer==='yes' && reply.fresh && reply.at<x.premium.until &&
      (reply.at>=x.standard.until || x.premium.value>x.standard.value)){
    return {code:'REVIEW_BP',authority:'none'}
  }
  return reply.at<x.standard.until?{code:'REVIEW_B1',authority:'none'}:none
}
