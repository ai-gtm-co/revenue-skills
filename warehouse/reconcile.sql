-- Return zero rows on a consistent snapshot. Business holds remain visible in exception.
SELECT 'booking_bridge' AS fault FROM v_booking_bridge
 WHERE visible_minor - missing_minor + duplicated_minor <> naive_minor
UNION ALL
SELECT 'booking_grain' FROM run WHERE
 (SELECT count(*) FROM fact_booking WHERE known_on <= cut) <> (SELECT count(*) FROM v_booking)
UNION ALL
SELECT 'incomplete_plan' FROM fact_request r LEFT JOIN fact_route p USING (lead_id)
 GROUP BY r.lead_id HAVING count(p.plan) <> 2
UNION ALL
SELECT 'ineligible_assignment' FROM fact_route p JOIN fact_request r USING (lead_id)
 JOIN dim_account a USING (account_id)
 WHERE (a.restriction <> 'allow' AND p.outcome <> 'EXCLUDED') OR p.start_minute > r.due_minute
UNION ALL
SELECT 'estimate_scope' FROM fact_opportunity d LEFT JOIN fact_estimate e USING (deal_id)
 WHERE e.deal_id IS NULL OR e.high_minor > d.amount_minor
UNION ALL
SELECT 'missing_rate' FROM run r CROSS JOIN fact_estimate e WHERE r.point_available = 1 AND e.base_minor IS NULL
UNION ALL
SELECT 'forecast_bounds' FROM v_forecast
 WHERE downside_minor > upside_minor OR base_minor < downside_minor OR base_minor > upside_minor
UNION ALL
SELECT 'account_grain' FROM v_booking_bridge WHERE visible_minor <> (SELECT sum(booked_minor) FROM v_account)
UNION ALL
SELECT 'delivery_barrier' FROM fact_delivery
 WHERE blocked_at IS NULL AND stream_offset >= (SELECT min(blocked_at) FROM fact_delivery)
UNION ALL
SELECT 'hold_without_exception' FROM run WHERE status='HOLD' AND NOT EXISTS (SELECT 1 FROM exception);
