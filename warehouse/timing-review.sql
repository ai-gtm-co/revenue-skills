-- Run against desk.py --warehouse. Keep the edition and unit in the grouping key.
-- 1. Reconstruct the working order. An unseen or suppressed request must have no rank.
SELECT o.edition, o.value AS position, o.record, f.value AS finish_work_min,
       b.value AS remaining_min, b.value - f.value AS slack_min
FROM observation o
JOIN observation f USING(edition,record)
JOIN observation b USING(edition,record)
JOIN review v USING(edition)
WHERE v.desk='intake' AND o.name='rank' AND o.value IS NOT NULL
  AND f.name='finish_work_min' AND b.name='remaining_min'
ORDER BY o.edition, position;

-- 2. A cancellation and a late order may offset. Preserve both movements.
SELECT o.edition, r.action, count(*) AS events, sum(o.value) AS signed_minor,
       sum(abs(o.value)) AS gross_minor, sum(c.value) AS count_change,
       sum(c.value<>0) AS count_corrections
FROM observation o JOIN observation c USING(edition,record)
JOIN linked_record r USING(edition,record) JOIN review v USING(edition)
WHERE v.desk='adjustments' AND o.name='delta_minor' AND c.name='count_change'
  AND o.value IS NOT NULL AND r.held=0
GROUP BY o.edition, r.action ORDER BY o.edition,r.action;

-- 3. Weighted open pipeline, closed wins and exceptions have different meanings.
SELECT r.edition, r.action, count(*) AS lines, sum(w.value) AS supported_minor,
       sum(abs(d.value)) AS absolute_variance_minor
FROM linked_record r JOIN review v USING(edition)
JOIN observation w USING(edition,record) JOIN observation d USING(edition,record)
WHERE v.desk='vintages' AND w.name='weighted_minor' AND d.name='variance_minor'
GROUP BY r.edition,r.action ORDER BY r.edition,r.action;

-- 4. These are known subtotals. A pending lane withholds its balance.
SELECT edition,currency,count(*) AS expected_lanes,count(net_minor) AS ready_lanes,
       sum(net_minor) AS known_minor,
       CASE WHEN count(*)=count(net_minor) THEN sum(net_minor) END AS complete_minor
FROM native_balance GROUP BY edition,currency ORDER BY edition,currency;

-- 5. A changed definition or incomplete lane can never support a rate. Expect zero rows.
SELECT o.edition,o.record,r.action,o.value
FROM observation o JOIN linked_record r USING(edition,record)
JOIN review v USING(edition)
WHERE v.desk='dispatches' AND r.action<>'COMPARABLE'
  AND o.name='improvement_bps' AND o.value IS NOT NULL;
