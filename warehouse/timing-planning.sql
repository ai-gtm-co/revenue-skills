-- Run on a tradeoffs.py scenario database. Empty selections must survive.
SELECT p.id,p.desk,p.label,p.chosen,p.records_changed,c.metric,
       c.baseline,c.proposed,c.difference
FROM planning p JOIN contrasts c ON c.id=p.id
WHERE c.metric IN ('points','unused_min','proposed_minor','count_corrections',
 'open_weighted_minor','won_minor','unpriced','comparable','waiting')
ORDER BY p.id,c.metric;

-- Which decisions changed, including a loss of attribution or supporting evidence?
SELECT s.id,s.label,m.record,m.original_action,m.proposed_action
FROM scenario s LEFT JOIN movement m ON m.scenario_id=s.id
ORDER BY s.id,m.record;

-- A report may cite a later version even under a looser tolerance. Never reinstate it.
SELECT s.label,m.record FROM movement m JOIN scenario s ON s.id=m.scenario_id
JOIN cut k ON k.id=1
WHERE k.desk='vintages' AND m.original_action='LATER' AND m.proposed_action IN ('OPEN','WON');
