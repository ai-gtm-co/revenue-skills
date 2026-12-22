-- Run on a two-edition review exported by changes.py. No source texts are stored.
-- 1. Which records have a confirmed restriction even after reconciliation?
SELECT r.desk, r.day, t.record, t.previous_action, t.current_action, t.outcome
FROM transitions t
JOIN review r ON r.edition='current'
WHERE r.state='REVIEW' AND t.current_action IN
  ('WATCH','DISPUTED','RESTRICTED','REFRESH','WITHHOLD','RESCOPE','DENY','NO_EDITION','NO_FIT','WAITLIST')
ORDER BY t.record;

-- 2. Separate corrected issues from shifts caused by reallocating scarce capacity.
SELECT outcome, previous_action, current_action, count(*) AS records
FROM transitions
WHERE previous_action <> current_action OR outcome <> 'CLEAR'
GROUP BY outcome, previous_action, current_action
ORDER BY outcome, previous_action, current_action;

-- 3. Count affected records independently for each cause. Never sum overlapping causes.
SELECT a.cause, count(*) AS original_records,
       count(*) FILTER (WHERE b.cause IS NULL) AS no_longer_flagged
FROM reason a LEFT JOIN reason b
ON b.edition='current' AND a.record=b.record AND a.cause=b.cause
WHERE a.edition='original'
GROUP BY a.cause ORDER BY original_records DESC, a.cause;
