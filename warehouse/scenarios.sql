-- A store captures one dated comparison. Keep manual control failures separate from null measures.
CREATE TABLE cut (
  id INTEGER PRIMARY KEY CHECK (id=1),
  desk TEXT NOT NULL, as_of TEXT NOT NULL, scope TEXT NOT NULL, currency TEXT NOT NULL,
  authority TEXT NOT NULL CHECK (authority='none'), external_actions INTEGER NOT NULL CHECK (external_actions=0)
) STRICT;

CREATE TABLE scenario (
  id INTEGER PRIMARY KEY CHECK (id>=0),
  cut_id INTEGER NOT NULL REFERENCES cut,
  label TEXT NOT NULL, setting TEXT NOT NULL, setting_value TEXT,
  state TEXT NOT NULL CHECK (state IN ('HOLD','REVIEW')),
  CHECK ((id=0)=(setting='baseline'))
) STRICT;

CREATE TABLE exception (
  scenario_id INTEGER NOT NULL REFERENCES scenario, reason TEXT NOT NULL,
  PRIMARY KEY (scenario_id,reason)
) STRICT;

CREATE TABLE selection (
  scenario_id INTEGER NOT NULL REFERENCES scenario,
  policy TEXT NOT NULL CHECK (policy IN ('primary','downside')),
  choice TEXT NOT NULL, PRIMARY KEY (scenario_id,policy,choice)
) STRICT;

CREATE TABLE measure (
  scenario_id INTEGER NOT NULL REFERENCES scenario, metric TEXT NOT NULL, amount INTEGER,
  PRIMARY KEY (scenario_id,metric)
) STRICT;

CREATE TABLE movement (
  scenario_id INTEGER NOT NULL REFERENCES scenario,
  record TEXT NOT NULL, original_action TEXT NOT NULL, proposed_action TEXT NOT NULL,
  from_route TEXT, to_route TEXT, PRIMARY KEY (scenario_id,record)
) STRICT;

-- Keep metric rows at scenario grain. Joining them to raw choices before summing overstates totals.
CREATE VIEW contrasts AS
SELECT s.id, s.label, s.state, x.metric, b.amount AS baseline, x.amount AS proposed,
       x.amount-b.amount AS difference
FROM scenario s JOIN measure x ON x.scenario_id=s.id
JOIN measure b ON b.scenario_id=0 AND b.metric=x.metric;

CREATE VIEW choice_changes AS
SELECT s.id, s.label, 'enter' AS kind, a.policy, a.choice
FROM scenario s JOIN selection a ON a.scenario_id=s.id
WHERE NOT EXISTS (SELECT 1 FROM selection b WHERE b.scenario_id=0 AND b.choice=a.choice AND b.policy=a.policy)
UNION ALL
SELECT s.id, s.label, 'leave', b.policy, b.choice
FROM scenario s JOIN selection b ON b.scenario_id=0
WHERE NOT EXISTS (SELECT 1 FROM selection a WHERE a.scenario_id=s.id AND b.choice=a.choice AND b.policy=a.policy);

CREATE VIEW planning AS
WITH selections AS (
  SELECT scenario_id, count(*) FILTER (WHERE policy='primary') AS chosen,
         count(*) FILTER (WHERE policy='downside') AS protected FROM selection GROUP BY scenario_id
), moved AS (
  SELECT scenario_id, count(*) AS records_changed FROM movement GROUP BY scenario_id
)
SELECT s.id, s.label, s.state, c.desk, c.as_of, c.currency,
       coalesce(p.chosen,0) AS chosen, coalesce(p.protected,0) AS protected,
       coalesce(m.records_changed,0) AS records_changed
FROM scenario s JOIN cut c ON c.id=s.cut_id
LEFT JOIN selections p ON p.scenario_id=s.id LEFT JOIN moved m ON m.scenario_id=s.id;
