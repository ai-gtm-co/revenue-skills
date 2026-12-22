import {reviewQuestion} from './question-review.mjs'

const check=valid=>{if(!valid)throw TypeError('Check the approved option book, decision minute and expiry.')}

export function fromApproval(policy,desk){
  check(desk?.schema==='deal-desk/1' && desk.state==='REVIEW' && desk.unit==='USD-cent' &&
    desk.authority==='none' && desk.external_actions===0 && desk.as_of===policy.now &&
    Number.isSafeInteger(desk.review_before) && desk.review_before>policy.now &&
    policy.standard.until<=desk.review_before && policy.premium.until<=desk.review_before &&
    Number.isSafeInteger(desk.joint_cost_minor) && desk.joint_cost_minor>0 &&
    desk.flexible_minor-desk.keeping_all_minor===desk.joint_cost_minor &&
    desk.flexible_minor===policy.premium.value && desk.keeping_all_minor===policy.standard.value)
  return {...policy,standard:{value:desk.keeping_all_minor,until:policy.standard.until},
    premium:{value:desk.flexible_minor,until:policy.premium.until}}
}

/** Integral minutes, exclusive expiries. Branch values change only at expiry.
 * A threshold is conditional on the cost and option values for that interval. */
export function waitReview(input,permissions){
  const summarize=delay=>{
    const result=reviewQuestion({...input,delay},permissions.atReply===false
      ? {...permissions,atUse:false} : permissions)
    const gain=result.by_mean_with_floor==='DRAFT_QUESTION'
    const available=result.due!==null
    const choice=!result.attainable_floor?'HOLD':gain?'ASK_FOR_REVIEW':
      result.immediate_minor<input.minimum?'HOLD':result.fallback
    const threshold=result.strict_yes_above
    const floor_ok=available && result.floor_minor>=input.minimum
    const loss=available?Math.max(0,result.immediate_minor-result.floor_minor):null
    const can_flip=floor_ok && threshold!==null && threshold.numerator<threshold.denominator
    return {delay,choice,can_flip,worst_loss:loss,threshold,floor_ok,immediate:result.immediate_minor,
      mean:result.mean_minor,guaranteed:result.floor_minor,due:result.due,reasons:result.reasons}
  }
  const selected=summarize(input.delay)
  const boundaries=[...new Set([1,input.standard.until-input.now,input.premium.until-input.now,100001])]
    .filter(d=>d>0 && d<=100001).sort((a,b)=>a-b)
  const periods=boundaries.slice(0,-1).map((start,i)=>({...summarize(start),through:boundaries[i+1]-1}))
  const last=periods.filter(p=>p.choice==='ASK_FOR_REVIEW').at(-1)
  return {schema:'wait-review/1',authority:'none',external_actions:0,unit:'USD-cent',
    now:input.now,weighted:input.mass!==null,last_wait:last?.through??null,selected,periods,
    recheck_at_reply:permissions.atReply}
}
