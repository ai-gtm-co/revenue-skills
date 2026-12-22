-- Execute on a local database created by tradeoffs.py --warehouse.
-- Stable record counts and selections at one row per alternative.
SELECT * FROM planning ORDER BY id;

-- Find the first higher spend ceiling with a strictly better affordable mix.
-- The first strictly improving ceiling is included if within the supported input range.
SELECT s.label, x.baseline, x.proposed, x.difference
FROM scenario s JOIN contrasts x USING (id)
WHERE s.setting='ceiling_minor' AND x.metric='net_minor' AND x.difference>0
ORDER BY CAST(s.setting_value AS INTEGER) LIMIT 1;

-- An unavailable comparison is different from a comparison of zero.
SELECT id, label, metric FROM contrasts WHERE proposed IS NULL ORDER BY id, metric;

-- Inspect who moved, including a switch between two routes on the same request.
SELECT s.label, m.record, m.original_action, m.proposed_action, m.from_route, m.to_route
FROM movement m JOIN scenario s ON m.scenario_id=s.id ORDER BY s.id, m.record;

-- A policy can change membership even when its total number of selections is constant.
SELECT * FROM choice_changes ORDER BY id, policy, kind, choice;
