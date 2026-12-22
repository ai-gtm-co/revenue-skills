-- Supply facts and versions at source grain. Use one business scope and currency.
-- Bind :as_of to the reporting cut. Keep unmatched facts on the left.
WITH per_fact AS (
    SELECT f.id, f.amount_minor AS source_minor, COUNT(v.id) AS matches
    FROM facts f
    LEFT JOIN versions v
      ON v.account = f.account
     AND v.recorded <= :as_of
     AND v.valid_from <= f.effective
     AND (v.valid_to IS NULL OR f.effective < v.valid_to)
    WHERE f.recorded <= :as_of
    GROUP BY f.id, f.amount_minor
)
SELECT id, source_minor, matches, source_minor * matches AS joined_minor,
       CASE WHEN matches > 1 THEN (matches-1)*source_minor ELSE 0 END AS inflation_minor,
       CASE WHEN matches = 0 THEN source_minor ELSE 0 END AS missing_minor,
       CASE WHEN matches = 0 THEN 'NO_VERSION' WHEN matches > 1 THEN 'FANOUT' ELSE 'UNIQUE' END AS result
FROM per_fact ORDER BY id;
