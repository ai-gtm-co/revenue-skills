-- SQLite 3.37 or later, one scope, cutoff and currency per database.
-- Monetary columns contain integer minor units. Invoice amounts in the
-- receivables export already reflect credits. Never subtract credits twice.
PRAGMA foreign_keys = ON;

CREATE TABLE accounts (
    id TEXT PRIMARY KEY, purchased INTEGER NOT NULL CHECK (purchased > 0),
    incident INTEGER NOT NULL CHECK (incident IN (0, 1))
) STRICT;

CREATE TABLE deals (
    id TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts,
    revision TEXT NOT NULL, amount INTEGER NOT NULL CHECK (amount >= 0),
    UNIQUE (id, account, revision)
) STRICT;

CREATE TABLE orders (
    id TEXT PRIMARY KEY, deal TEXT NOT NULL UNIQUE, account TEXT NOT NULL,
    revision TEXT NOT NULL, signed TEXT, start TEXT NOT NULL, owner TEXT,
    FOREIGN KEY (deal, account, revision) REFERENCES deals (id, account, revision),
    UNIQUE (id, account)
) STRICT;

CREATE TABLE lines (
    id TEXT PRIMARY KEY, "order" TEXT NOT NULL REFERENCES orders,
    amount INTEGER NOT NULL CHECK (amount >= 0)
) STRICT;

CREATE TABLE schedule (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, due TEXT NOT NULL,
    amount INTEGER NOT NULL CHECK (amount >= 0), "order" TEXT NOT NULL,
    FOREIGN KEY ("order", account) REFERENCES orders (id, account),
    UNIQUE (id, account)
) STRICT;

CREATE TABLE postings (
    id TEXT PRIMARY KEY, schedule TEXT NOT NULL, account TEXT NOT NULL,
    issued TEXT NOT NULL, kind TEXT NOT NULL CHECK (kind IN ('invoice','credit')),
    invoice TEXT, amount INTEGER NOT NULL CHECK (amount > 0),
    CHECK ((kind = 'credit') = (invoice IS NOT NULL)),
    FOREIGN KEY (schedule, account) REFERENCES schedule (id, account),
    FOREIGN KEY (invoice, schedule, account) REFERENCES postings (id, schedule, account)
        DEFERRABLE INITIALLY DEFERRED,
    UNIQUE (id, schedule, account), UNIQUE (id, account, issued)
) STRICT;

CREATE TABLE invoices (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, issued TEXT NOT NULL,
    due TEXT NOT NULL CHECK (due >= issued), amount INTEGER NOT NULL CHECK (amount >= 0),
    disputed INTEGER NOT NULL CHECK (disputed IN (0, 1)),
    FOREIGN KEY (id, account, issued) REFERENCES postings (id, account, issued)
) STRICT;

CREATE TABLE receipts (
    id TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts,
    received TEXT NOT NULL, amount INTEGER NOT NULL CHECK (amount > 0)
) STRICT;

CREATE TABLE allocations (
    id TEXT PRIMARY KEY, invoice TEXT NOT NULL REFERENCES invoices,
    receipt TEXT NOT NULL REFERENCES receipts, amount INTEGER NOT NULL CHECK (amount > 0)
) STRICT;

CREATE TABLE milestones (
    id TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts, owner TEXT,
    due TEXT NOT NULL, done TEXT
) STRICT;

CREATE TABLE edges (
    id TEXT PRIMARY KEY, prior TEXT NOT NULL REFERENCES milestones,
    later TEXT NOT NULL REFERENCES milestones, CHECK (prior <> later), UNIQUE (prior, later)
) STRICT;

CREATE TABLE usage (
    id TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts,
    start TEXT NOT NULL, end TEXT NOT NULL CHECK (end >= start),
    seats INTEGER NOT NULL CHECK (seats > 0), active INTEGER NOT NULL CHECK (active >= 0),
    method TEXT NOT NULL, complete INTEGER NOT NULL CHECK (complete IN (0, 1))
) STRICT;

CREATE INDEX posting_parent ON postings (invoice);
CREATE INDEX allocation_invoice ON allocations (invoice);
CREATE INDEX allocation_receipt ON allocations (receipt);
CREATE INDEX line_order ON lines ("order");
CREATE INDEX schedule_order ON schedule ("order");

-- Aggregate each child separately. A raw line x schedule join would inflate
-- the example's two-line, two-instalment order from 20000 to 40000.
CREATE VIEW order_bridge AS
WITH priced AS (
    SELECT "order", SUM(amount) AS ordered_minor FROM lines GROUP BY "order"
), planned AS (
    SELECT "order", SUM(amount) AS scheduled_minor FROM schedule GROUP BY "order"
)
SELECT o.account, o.id AS order_id, d.id AS deal, d.amount AS won_minor,
       COALESCE(l.ordered_minor, 0) AS ordered_minor,
       COALESCE(s.scheduled_minor, 0) AS scheduled_minor,
       d.amount - COALESCE(l.ordered_minor, 0) AS order_gap_minor,
       d.amount - COALESCE(s.scheduled_minor, 0) AS schedule_gap_minor
FROM orders o JOIN deals d ON d.id = o.deal
LEFT JOIN priced l ON l."order" = o.id
LEFT JOIN planned s ON s."order" = o.id;

-- One row per invoice. A receipt can cover several invoices and vice versa.
CREATE VIEW invoice_bridge AS
WITH credits AS (
    SELECT invoice, SUM(amount) AS credit_minor FROM postings WHERE kind = 'credit' GROUP BY invoice
), paid AS (
    SELECT invoice, SUM(amount) AS applied_minor FROM allocations GROUP BY invoice
)
SELECT i.account, i.id AS invoice_id, p.schedule, i.due, i.disputed,
       p.amount AS gross_minor, COALESCE(c.credit_minor, 0) AS credit_minor,
       i.amount AS net_minor, COALESCE(a.applied_minor, 0) AS applied_minor,
       i.amount - COALESCE(a.applied_minor, 0) AS open_minor,
       p.amount - COALESCE(c.credit_minor, 0) - i.amount AS posting_gap_minor
FROM invoices i JOIN postings p ON p.id = i.id AND p.kind = 'invoice'
LEFT JOIN credits c ON c.invoice = i.id
LEFT JOIN paid a ON a.invoice = i.id;

-- One row per customer. Unapplied cash stays separate from the open balance.
CREATE VIEW account_bridge AS
WITH won AS (
    SELECT account, SUM(won_minor) AS won_minor, SUM(ordered_minor) AS ordered_minor,
           SUM(scheduled_minor) AS scheduled_minor FROM order_bridge GROUP BY account
), ar AS (
    SELECT account, SUM(net_minor) AS billed_minor, SUM(open_minor) AS open_minor,
           SUM(applied_minor) AS applied_minor,
           SUM(CASE WHEN disputed THEN open_minor ELSE 0 END) AS disputed_minor
    FROM invoice_bridge GROUP BY account
), cash AS (
    SELECT account, SUM(amount) AS received_minor FROM receipts GROUP BY account
)
SELECT c.id AS account, w.won_minor, w.ordered_minor, w.scheduled_minor,
       COALESCE(a.billed_minor, 0) AS billed_minor, COALESCE(a.open_minor, 0) AS open_minor,
       COALESCE(a.disputed_minor, 0) AS disputed_minor, COALESCE(a.applied_minor, 0) AS applied_minor,
       COALESCE(r.received_minor, 0) AS received_minor,
       COALESCE(r.received_minor, 0) - COALESCE(a.applied_minor, 0) AS unapplied_minor
FROM accounts c LEFT JOIN won w ON w.account = c.id
LEFT JOIN ar a ON a.account = c.id
LEFT JOIN cash r ON r.account = c.id;

-- One row per win. Reduce invoices to the contract before bringing in won value.
-- A receipt may span several deals. Only its separate applications follow them.
CREATE VIEW deal_cash_bridge AS
WITH settled AS (
    SELECT s."order" AS order_id, COUNT(i.invoice_id) AS invoice_count,
           SUM(i.gross_minor) AS gross_minor, SUM(i.credit_minor) AS credit_minor,
           SUM(i.net_minor) AS billed_minor, SUM(i.applied_minor) AS applied_minor,
           SUM(i.open_minor) AS open_minor
    FROM schedule s JOIN invoice_bridge i ON i.schedule = s.id AND i.account = s.account
    GROUP BY s."order"
)
SELECT o.account, o.deal, o.id AS order_id, d.amount AS won_minor,
       COALESCE(p.invoice_count, 0) AS invoice_count,
       COALESCE(p.gross_minor, 0) AS gross_minor,
       COALESCE(p.credit_minor, 0) AS credit_minor,
       COALESCE(p.billed_minor, 0) AS billed_minor,
       COALESCE(p.applied_minor, 0) AS applied_minor,
       COALESCE(p.open_minor, 0) AS open_minor
FROM orders o JOIN deals d ON d.id = o.deal
LEFT JOIN settled p ON p.order_id = o.id;
