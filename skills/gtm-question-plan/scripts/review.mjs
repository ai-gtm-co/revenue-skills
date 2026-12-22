import {decodeEdition} from './edition.mjs'
import {timing} from './engine/index.mjs'
import {record, id} from './engine/src/contract.mjs'

function review(s) {
  record(s,['schema','evidence','objective','window'],'input')
  if (s.schema!=='question-window/1' || !['floor','mean'].includes(s.objective)) throw new TypeError()
  id(s.evidence,'evidence')
  const table=timing(s.window)
  if (!s.window.disclose) return {schema:'question-review/1',state:'HOLD',reason:'DISCLOSURE',
    evidence:[],handoff:'Keep the question private. Request a permitted alternative.'}
  const pick=s.objective==='mean'?table.highestMean:table.highestFloor
  const selected=table.rows.find(r=>r.mode===pick)
  const useful=selected.branches.some(b=>b.draft)
  return {schema:'question-review/1',state:useful?'REVIEW':'HOLD',reason:useful?'WINDOW':'NO_OPEN_DRAFT',
    evidence:[s.evidence],choice:useful?pick:null,comparison:table,
    handoff:useful?'Recheck the clock and prior rights before any draft.':
      'Refresh availability with the desk. No answer can restore an expired choice.'}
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
