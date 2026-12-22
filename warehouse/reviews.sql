-- One optional baseline and one current review of the same desk, scope and currency.
-- Null measures stay unavailable. This store omits source rows and arbitrary text fields.
CREATE TABLE review (
  edition TEXT PRIMARY KEY CHECK (edition IN ('original','current')),
  desk TEXT NOT NULL, day TEXT NOT NULL, scope TEXT NOT NULL, currency TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('HOLD','REVIEW')),
  held_checks INTEGER NOT NULL, linked_exceptions INTEGER NOT NULL
) STRICT;

CREATE TABLE assessment (
  edition TEXT NOT NULL REFERENCES review, skill TEXT NOT NULL,
  owner TEXT NOT NULL, state TEXT NOT NULL, held INTEGER NOT NULL, population INTEGER NOT NULL,
  next_action TEXT NOT NULL, PRIMARY KEY (edition,skill)
) STRICT;

CREATE TABLE measure (
  edition TEXT NOT NULL REFERENCES review, name TEXT NOT NULL,
  value INTEGER, PRIMARY KEY (edition,name)
) STRICT;

CREATE TABLE linked_record (
  edition TEXT NOT NULL REFERENCES review, record TEXT NOT NULL, action TEXT NOT NULL,
  held INTEGER NOT NULL CHECK (held IN (0,1)),
  PRIMARY KEY (edition,record)
) STRICT;

CREATE TABLE reason (
  edition TEXT NOT NULL, record TEXT NOT NULL, cause TEXT NOT NULL,
  PRIMARY KEY (edition,record,cause),
  FOREIGN KEY (edition,record) REFERENCES linked_record
) STRICT;

CREATE TABLE observation (
  edition TEXT NOT NULL, record TEXT NOT NULL, name TEXT NOT NULL, value INTEGER,
  PRIMARY KEY (edition,record,name),
  FOREIGN KEY (edition,record) REFERENCES linked_record
) STRICT;

-- Native cash keeps its currency. The same record may have a different reporting currency.
CREATE TABLE native_balance (
  edition TEXT NOT NULL, record TEXT NOT NULL,
  currency TEXT NOT NULL CHECK (currency GLOB '[A-Z][A-Z][A-Z]'),
  net_minor INTEGER, PRIMARY KEY (edition,record),
  FOREIGN KEY (edition,record) REFERENCES linked_record
) STRICT;

CREATE VIEW changes AS
SELECT a.name, a.value AS original, b.value AS current_value,
       b.value - a.value AS change
FROM measure a JOIN measure b ON b.name=a.name
WHERE a.edition='original' AND b.edition='current';

CREATE VIEW transitions AS
SELECT a.record, a.action AS previous_action, b.action AS current_action,
       CASE WHEN a.held=1 AND b.held=0 THEN 'RESOLVED'
            WHEN a.held=0 AND b.held=1 THEN 'NEW'
            WHEN b.held=1 THEN 'STILL_HELD' ELSE 'CLEAR' END AS outcome
FROM linked_record a JOIN linked_record b ON a.record=b.record
WHERE a.edition='original' AND b.edition='current';

-- One record stays one row even if it has several issues and several observations.
CREATE VIEW worklist AS
WITH issues AS (
    SELECT edition, record, count(*) AS reason_count FROM reason GROUP BY edition,record
)
SELECT r.edition, r.record, r.action, coalesce(i.reason_count,0) AS reason_count
FROM linked_record r LEFT JOIN issues i USING (edition, record)
WHERE r.held=1;

CREATE VIEW by_owner AS
SELECT edition,owner,count(*) AS checks_held,sum(held) AS check_findings
FROM assessment WHERE state='HOLD' GROUP BY edition,owner;
