-- Run independently in any decision store created by workflows/desk.py.
-- A stored edition is a snapshot of a review, never proof that an action ran.

-- 1. What changed in comparable measures? Withheld values keep their nulls.
SELECT name, original, current_value, change FROM changes ORDER BY name;

-- 2. Which records moved out of hold while keeping their identity?
SELECT record, previous_action, current_action, outcome
FROM transitions ORDER BY record;

-- 3. Who has unresolved checks? Findings count within checks and can overlap.
SELECT edition, owner, checks_held, check_findings
FROM by_owner ORDER BY edition, checks_held DESC, owner;

-- 4. What should be investigated first? One row per held record.
SELECT edition, record, action, reason_count
FROM worklist ORDER BY edition, reason_count DESC, record;

-- 5. Which reasons are attached to each remaining hold?
SELECT edition, record, cause FROM reason ORDER BY edition, record, cause;

-- 6. What evidence was missing or changed at the same grain?
SELECT a.record, a.name, a.value AS original, b.value AS revised
FROM observation a JOIN observation b USING(record,name)
WHERE a.edition='original' AND b.edition='current' AND a.value IS NOT b.value
ORDER BY a.record, a.name;
