-- Use a local snapshot produced by workflows/operations.py.
-- 1. What can be reviewed, and how much of the target depends on planned work?
SELECT currency, pipeline_status, booked_minor, downside_minor, base_minor, upside_minor,
       target_minor - base_minor AS signed_gap_minor
  FROM v_forecast;

-- 2. Which bookings have no valid account version or more than one?
SELECT booking_id, effective_on, account_id, matches, outcome, amount_minor
  FROM v_booking WHERE matches <> 1 ORDER BY effective_on, booking_id;

-- 3. Is the same territory better off after the proposed change?
SELECT planned_area, movement, count(*) AS requests, sum(value_minor) AS value_minor
  FROM v_route_change GROUP BY planned_area, movement ORDER BY planned_area, movement;

-- 4. Which review requires the largest capacity buffer?
SELECT p.rep, p.plan, count(*) AS responses, min(r.due_minute - p.start_minute) AS tightest_slack
  FROM fact_route p JOIN fact_request r USING (lead_id)
 WHERE p.outcome='PLANNED' GROUP BY p.rep, p.plan ORDER BY tightest_slack, p.rep, p.plan;

-- 5. How large is the contribution of the highest weighted in-period opportunity?
SELECT o.deal_id, o.account_id, o.stage, o.watch, e.known, e.unknown,
       e.base_minor, f.base_minor - e.base_minor AS forecast_if_slipped_minor
  FROM fact_opportunity o JOIN fact_estimate e USING (deal_id) CROSS JOIN v_forecast f
 WHERE e.in_period=1 ORDER BY e.base_minor DESC, o.deal_id;

-- 6. Which unresolved operation is blocking later observations?
SELECT stream_offset, delivery_key, entity_id, state, attempts, earliest_second
  FROM fact_delivery WHERE blocked_at IS NOT NULL ORDER BY stream_offset LIMIT 1;

-- 7. Do equal totals conceal a wrong destination or a changed permission?
SELECT destination, planned_version, actual_version, delta_minor, expanded_permission
  FROM fact_readback
 WHERE differences > 0 OR actual_version IS NULL OR planned_version IS NULL
 ORDER BY expanded_permission DESC, abs(delta_minor) DESC, destination;

-- 8. Keep realized and open amounts at their own grains.
SELECT account_id, booked_minor, disputed_minor, open_minor, weighted_minor
  FROM v_account WHERE disputed_minor > 0 OR open_minor > 0 ORDER BY account_id;

-- 9. Count entities once per review even if several rules fired.
SELECT owner, review, count(DISTINCT record_id) AS held_records, count(*) AS flags
  FROM exception GROUP BY owner, review ORDER BY held_records DESC, review;
