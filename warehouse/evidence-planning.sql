-- Run on a policy comparison exported by tradeoffs.py.
-- 1. Keep tradeoffs visible even when the new plan chooses nobody.
SELECT p.id, p.desk, p.label, p.chosen, p.records_changed, c.metric,
       c.baseline, c.proposed, c.difference
FROM planning p JOIN contrasts c ON c.id=p.id
WHERE p.state='REVIEW' AND c.metric IN
  ('points','used_min','limited','live_inspection','reuse','denied','matched','open')
ORDER BY p.id,c.metric;

-- 2. Which request was rerouted, lost, newly covered or affected without a change to its action?
SELECT s.label, m.record, m.original_action, m.proposed_action, m.from_route, m.to_route
FROM movement m JOIN scenario s ON s.id=m.scenario_id
WHERE s.state='REVIEW'
ORDER BY s.id,m.record;

-- 3. A repeated advocate in a single reference plan is an error. Expect zero rows.
-- Choices use two opaque IDs with the reserved separator ' / '.
WITH assignments AS (
  SELECT scenario_id, substr(choice,instr(choice,' / ')+3) AS advocate
  FROM selection JOIN cut ON cut.id=1
  WHERE cut.desk='references' AND policy='primary'
)
SELECT scenario_id, advocate, count(*) AS uses
FROM assignments GROUP BY scenario_id, advocate HAVING count(*)>1;
