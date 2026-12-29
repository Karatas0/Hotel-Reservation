-- Hotel Booking System: index test. Run only on the test database (hotel_test), it adds 200000 old bookings.

SET client_min_messages = warning;
SET max_parallel_workers_per_gather = 0;

ALTER TABLE bookings DISABLE TRIGGER booking_status_log;
INSERT INTO bookings (guest_id, room_id, check_in_date, check_out_date, total_room_price, booking_status, preferences)
SELECT 7 + n % 19,
       1 + n % 24,
       CURRENT_DATE - 100 - n % 1800,
       CURRENT_DATE - 100 - n % 1800 + 1 + n % 5,
       (1 + n % 5) * (900 + n % 24 * 100),
       'CHECKED_OUT',
       CASE WHEN n % 200 = 0 THEN '{"pet": true}'::jsonb
            WHEN n % 3 = 0 THEN '{"arrival": {"time": "14:00"}}'::jsonb
            ELSE '{}'::jsonb END
FROM generate_series(1, 200000) AS n;
ALTER TABLE bookings ENABLE TRIGGER booking_status_log;

DROP INDEX IF EXISTS idx_bookings_check_in;
DROP INDEX IF EXISTS idx_bookings_preferences;
VACUUM ANALYZE bookings;

\echo 'QUERY 1 BEFORE: bookings of one month by room type'
EXPLAIN (ANALYZE, BUFFERS)
SELECT rt.type_name, COUNT(*) AS bookings, SUM(b.total_room_price) AS revenue
FROM bookings b
JOIN rooms r ON r.room_id = b.room_id
JOIN room_types rt ON rt.room_type_id = r.room_type_id
WHERE b.booking_status <> 'CANCELLED'
  AND b.check_in_date >= DATE '2025-06-01' AND b.check_in_date < DATE '2025-07-01'
GROUP BY rt.type_name;

\echo 'QUERY 2 BEFORE: bookings with a pet'
EXPLAIN (ANALYZE, BUFFERS)
SELECT booking_id, guest_id, check_in_date FROM bookings WHERE preferences @> '{"pet": true}';

CREATE INDEX idx_bookings_check_in ON bookings (check_in_date);
CREATE INDEX idx_bookings_preferences ON bookings USING gin (preferences);
ANALYZE bookings;

\echo 'QUERY 1 AFTER'
EXPLAIN (ANALYZE, BUFFERS)
SELECT rt.type_name, COUNT(*) AS bookings, SUM(b.total_room_price) AS revenue
FROM bookings b
JOIN rooms r ON r.room_id = b.room_id
JOIN room_types rt ON rt.room_type_id = r.room_type_id
WHERE b.booking_status <> 'CANCELLED'
  AND b.check_in_date >= DATE '2025-06-01' AND b.check_in_date < DATE '2025-07-01'
GROUP BY rt.type_name;

\echo 'QUERY 2 AFTER'
EXPLAIN (ANALYZE, BUFFERS)
SELECT booking_id, guest_id, check_in_date FROM bookings WHERE preferences @> '{"pet": true}';
