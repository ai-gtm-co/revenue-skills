/** Owner-only rehearsal. Never return the question, a recipient or an action request. */
import {questionPolicy, recipient, response} from './question-policy.mjs'
import {record, requireThat} from './contract.mjs'

export function reviewQuestion(input, permissions) {
  record(permissions, ['atUse', 'atReply'], 'permissions')
  requireThat(typeof permissions.atUse === 'boolean' && typeof permissions.atReply === 'boolean',
    'RIGHT', 'permissions')
  // Check the original shape before combining rights. A new grant cannot revive an earlier denial.
  questionPolicy(input)
  const current = {...input, rights: input.rights && permissions.atUse}
  const plan = questionPolicy(current)
  const fallback = plan.immediate_minor
  const [yes, no, silence] = plan.net_if_asked ?? [null, null, null]
  const floorMet = plan.floor_minor !== null && plan.floor_minor >= input.minimum
  const canWait = plan.due !== null && plan.due < input.standard.until
  const choice = recipient(current).code
  const reply = (answer, fresh, at = plan.due) => response(current,
    {at, answer, fresh, currentRight: permissions.atReply}).code
  const reasons = []
  if (plan.due === null) reasons.push('NO_CURRENT_PERMISSION_OR_REVIEW')
  else {
    if (input.mass === null) reasons.push('WEIGHTS_UNSPECIFIED')
    if (!canWait) reasons.push('FALLBACK_CLOSED_AT_REPLY')
    if (plan.due >= input.premium.until) reasons.push('PREMIUM_CLOSED_AT_REPLY')
    if (!floorMet) reasons.push('FLOOR_BREACH')
    if (plan.mean_minor && plan.mean_minor.numerator <= fallback * plan.mean_minor.denominator)
      reasons.push('NO_STRICT_MEAN_GAIN')
  }
  return {
    minute: input.now, due: plan.due, immediate_minor: fallback, fallback: plan.fallback,
    mean_minor: plan.mean_minor, floor_minor: plan.floor_minor, silence_minor: silence,
    yes_minor: yes, no_minor: no, required_minor: input.minimum,
    strict_yes_above: plan.strict_yes_above, fallback_still_open: plan.due === null ? null : canWait,
    attainable_floor: fallback >= input.minimum || floorMet, reasons,
    by_mean_with_floor: plan.mean_with_minimum, by_guarantee: plan.maximin,
    recipient_code: choice, reply: choice !== 'DRAFT' ? null : {
      reviewed_yes: reply('yes', true), unreviewed_yes: reply('yes', false),
      no: reply('no', true), silence: reply('silence', false)
    }, authority: 'none', external_actions: 0
  }
}
