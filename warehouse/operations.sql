-- One immutable local reporting cut. Money is integer minor units of the declared currency.
PRAGMA foreign_keys = ON;
CREATE TABLE run (
  singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
  scope TEXT NOT NULL, cut TEXT NOT NULL, currency TEXT NOT NULL CHECK (length(currency) = 3),
  evidence TEXT NOT NULL UNIQUE CHECK (length(evidence) = 64),
  status TEXT NOT NULL CHECK (status IN ('HOLD', 'REVIEW')),
  target_minor INTEGER NOT NULL CHECK (target_minor >= 0),
  point_available INTEGER NOT NULL CHECK (point_available IN (0,1))
) STRICT;

CREATE TABLE decision (
  gate TEXT PRIMARY KEY, status TEXT NOT NULL CHECK (status IN ('HOLD','REVIEW')),
  blocker_count INTEGER NOT NULL CHECK (blocker_count >= 0),
  CHECK ((status = 'REVIEW') = (blocker_count = 0))
) STRICT;
CREATE TABLE exception (
  review TEXT NOT NULL, record_id TEXT NOT NULL, reason TEXT NOT NULL, owner TEXT NOT NULL,
  PRIMARY KEY (review, record_id, reason)
) STRICT;
CREATE TABLE dim_account (
  account_id TEXT PRIMARY KEY, planned_area TEXT, planned_segment TEXT,
  restriction TEXT NOT NULL CHECK (restriction IN ('allow','unknown','deny'))
) STRICT;
CREATE TABLE dim_account_version (
  version_id TEXT PRIMARY KEY, account_id TEXT NOT NULL, area TEXT NOT NULL,
  valid_from TEXT NOT NULL, valid_to TEXT, known_on TEXT NOT NULL,
  CHECK (valid_to IS NULL OR valid_to > valid_from)
) STRICT;
CREATE INDEX version_lookup ON dim_account_version(account_id,valid_from,known_on);
CREATE TABLE fact_booking (
  booking_id TEXT PRIMARY KEY, account_id TEXT NOT NULL REFERENCES dim_account,
  effective_on TEXT NOT NULL, known_on TEXT NOT NULL, amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
  CHECK (known_on >= effective_on)
) STRICT;
CREATE TABLE fact_migration (
  source_id TEXT PRIMARY KEY, destination TEXT NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('QUARANTINE','KEEP','UPDATE','CREATE')),
  before_version INTEGER, after_version INTEGER, exposure_minor INTEGER NOT NULL,
  CHECK ((action = 'QUARANTINE') = (after_version IS NULL))
) STRICT;
CREATE TABLE fact_readback (
  destination TEXT PRIMARY KEY, planned_version INTEGER, actual_version INTEGER,
  delta_minor INTEGER NOT NULL, differences INTEGER NOT NULL, expanded_permission INTEGER NOT NULL
) STRICT;
CREATE TABLE fact_delivery (
  stream_offset INTEGER PRIMARY KEY, delivery_key TEXT NOT NULL, entity_id TEXT NOT NULL,
  revision INTEGER NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL,
  earliest_second INTEGER, blocked_at INTEGER,
  CHECK ((state IN ('DONE','DUPLICATE')) = (blocked_at IS NULL))
) STRICT;
CREATE TABLE fact_request (
  lead_id TEXT PRIMARY KEY, account_id TEXT NOT NULL UNIQUE REFERENCES dim_account,
  due_minute INTEGER NOT NULL, priority INTEGER NOT NULL, value_minor INTEGER NOT NULL
) STRICT;
CREATE TABLE fact_route (
  lead_id TEXT NOT NULL REFERENCES fact_request,
  plan TEXT NOT NULL CHECK (plan IN ('baseline','proposal')),
  outcome TEXT NOT NULL, rep TEXT, start_minute INTEGER,
  PRIMARY KEY(lead_id,plan), UNIQUE(plan,rep,start_minute),
  CHECK ((outcome = 'PLANNED') = (rep IS NOT NULL)),
  CHECK ((rep IS NULL) = (start_minute IS NULL))
) STRICT;
CREATE TABLE fact_opportunity (
  deal_id TEXT PRIMARY KEY, account_id TEXT NOT NULL REFERENCES dim_account, stage TEXT NOT NULL,
  opened_on TEXT NOT NULL, expected_close TEXT NOT NULL, amount_minor INTEGER NOT NULL,
  buyer_events INTEGER NOT NULL, buyer_count INTEGER NOT NULL, watch INTEGER NOT NULL CHECK (watch IN (0,1)),
  CHECK (opened_on <= expected_close AND amount_minor >= 0)
) STRICT;
CREATE TABLE fact_estimate (
  deal_id TEXT PRIMARY KEY REFERENCES fact_opportunity, in_period INTEGER NOT NULL CHECK (in_period IN (0,1)),
  known INTEGER, won INTEGER, unknown INTEGER, rate_bps INTEGER,
  low_minor INTEGER NOT NULL, base_minor INTEGER, high_minor INTEGER NOT NULL,
  CHECK (rate_bps BETWEEN 0 AND 10000 AND won <= known),
  CHECK (0 <= low_minor AND low_minor <= high_minor AND base_minor BETWEEN low_minor AND high_minor)
) STRICT;

-- Preserve one result per visible fact, including zero matches. Never sum joined copies.
CREATE VIEW v_booking AS
SELECT f.booking_id, f.account_id, f.effective_on, f.amount_minor,
       count(d.version_id) AS matches,
       CASE WHEN count(d.version_id) = 1 THEN min(d.area) END AS credited_area,
       CASE count(d.version_id) WHEN 0 THEN 'NO_VERSION' WHEN 1 THEN 'UNIQUE' ELSE 'FANOUT' END AS outcome
  FROM fact_booking f JOIN run r ON r.singleton = 1
  LEFT JOIN dim_account_version d ON d.account_id = f.account_id AND d.known_on <= r.cut
   AND f.effective_on >= d.valid_from AND (d.valid_to IS NULL OR f.effective_on < d.valid_to)
 WHERE f.known_on <= r.cut
 GROUP BY f.booking_id, f.account_id, f.effective_on, f.amount_minor;

CREATE VIEW v_booking_bridge AS
SELECT coalesce(sum(amount_minor),0) AS visible_minor,
       coalesce(sum(CASE WHEN matches = 1 THEN amount_minor ELSE 0 END),0) AS unique_minor,
       coalesce(sum(CASE WHEN matches = 0 THEN amount_minor ELSE 0 END),0) AS missing_minor,
       coalesce(sum(CASE WHEN matches > 1 THEN (matches-1)*amount_minor ELSE 0 END),0) AS duplicated_minor,
       coalesce(sum(matches*amount_minor),0) AS naive_minor
  FROM v_booking;

CREATE VIEW v_route_change AS
SELECT l.lead_id, l.account_id, a.planned_area, l.value_minor, b.rep AS old_rep, p.rep AS new_rep,
       b.outcome AS baseline, p.outcome AS proposal, p.start_minute, l.due_minute - p.start_minute AS slack,
       CASE WHEN p.outcome = 'EXCLUDED' THEN 'EXCLUDED'
            WHEN b.rep IS NULL AND p.rep IS NOT NULL THEN 'GAIN'
            WHEN b.rep IS NOT NULL AND p.rep IS NULL THEN 'LOSS'
            WHEN p.rep IS NULL THEN 'UNSERVED'
            WHEN b.rep <> p.rep THEN 'TRANSFER' ELSE 'RETAIN' END AS movement
  FROM fact_request l JOIN dim_account a ON a.account_id = l.account_id
  JOIN fact_route b ON b.lead_id = l.lead_id AND b.plan = 'baseline'
  JOIN fact_route p ON p.lead_id = l.lead_id AND p.plan = 'proposal';

CREATE VIEW v_stage AS
SELECT d.stage, count(*) AS opportunities, sum(d.amount_minor) AS face_minor,
       sum(CASE WHEN d.watch = 1 THEN d.amount_minor ELSE 0 END) AS watch_minor,
       sum(e.low_minor) AS low_minor, sum(e.high_minor) AS high_minor,
       CASE WHEN count(e.base_minor)=count(*) THEN sum(e.base_minor) END AS base_minor
  FROM fact_opportunity d JOIN fact_estimate e ON e.deal_id = d.deal_id
 WHERE e.in_period = 1 GROUP BY d.stage;

-- Aggregate at each source grain before combining a booked amount with estimates.
CREATE VIEW v_forecast AS
WITH pipeline AS (
  SELECT coalesce(sum(low_minor),0) AS low_minor, coalesce(sum(base_minor),0) AS base_minor,
         coalesce(sum(high_minor),0) AS high_minor FROM fact_estimate
)
SELECT r.cut, r.currency, r.status, p.status AS pipeline_status, r.target_minor,
       b.visible_minor AS booked_minor, b.visible_minor + f.low_minor AS downside_minor,
       CASE WHEN r.point_available = 1 THEN b.visible_minor + f.base_minor END AS base_minor,
       b.visible_minor + f.high_minor AS upside_minor
  FROM run r CROSS JOIN v_booking_bridge b CROSS JOIN pipeline f JOIN decision p ON p.gate = 'pipeline';

CREATE VIEW v_account AS
WITH booked AS (
  SELECT account_id, sum(amount_minor) AS booked_minor,
         sum(CASE WHEN matches <> 1 THEN amount_minor ELSE 0 END) AS disputed_minor
    FROM v_booking GROUP BY account_id
), opened AS (
  SELECT o.account_id, sum(o.amount_minor) AS open_minor,
         CASE WHEN count(*) = count(e.base_minor) THEN sum(e.base_minor) END AS weighted_minor
    FROM fact_opportunity o JOIN fact_estimate e ON o.deal_id=e.deal_id
   WHERE e.in_period=1 GROUP BY o.account_id
)
SELECT a.account_id, a.planned_area, coalesce(b.booked_minor,0) AS booked_minor,
       coalesce(b.disputed_minor,0) AS disputed_minor, coalesce(o.open_minor,0) AS open_minor,
       CASE WHEN o.account_id IS NULL THEN 0 ELSE o.weighted_minor END AS weighted_minor
  FROM dim_account a LEFT JOIN booked b ON b.account_id=a.account_id
  LEFT JOIN opened o ON o.account_id=a.account_id;
