-- Hotel Booking System: transaction tests. Run on a fresh database. Parts 1 and 2 are rolled back.

\set ON_ERROR_STOP off

\echo '1. ROLLBACK after an error: GOLD is not a payment method, so nothing may be saved'
BEGIN;
UPDATE bookings SET booking_status = 'CHECKED_OUT' WHERE booking_id = 36;
UPDATE rooms SET status = 'CLEANING' WHERE room_number = '101';
INSERT INTO payments (booking_id, processed_by, amount, payment_method) VALUES (36, 3, 5600.00, 'GOLD');
ROLLBACK;

SELECT b.booking_status, r.status AS room_status,
       (SELECT COUNT(*) FROM payments WHERE booking_id = 36) AS payments
FROM bookings b JOIN rooms r ON r.room_id = b.room_id
WHERE b.booking_id = 36;

\echo '2. The same check-out without an error: all three changes are there before we take them back'
BEGIN;
CALL check_out_booking(36, 3, 'CARD');
SELECT b.booking_status, r.status AS room_status,
       (SELECT COUNT(*) FROM payments WHERE booking_id = 36) AS payments
FROM bookings b JOIN rooms r ON r.room_id = b.room_id
WHERE b.booking_id = 36;
ROLLBACK;

-- TWO SESSIONS
-- Open two psql windows, A and B, and write the lines in this order.
--
-- 3. Row lock with SELECT ... FOR UPDATE
--   A: BEGIN;
--   A: SELECT room_number FROM rooms WHERE room_id = 7 FOR UPDATE;
--   B: BEGIN;
--   B: SELECT room_number FROM rooms WHERE room_id = 7 FOR UPDATE;     (B waits)
--   A: INSERT INTO bookings (guest_id, room_id, check_in_date, check_in_time, check_out_date, total_room_price)
--      VALUES (7, 7, CURRENT_DATE + 90, '14:00', CURRENT_DATE + 92, 3100.00);
--   A: COMMIT;                                                        (B continues)
--   B: INSERT INTO bookings (guest_id, room_id, check_in_date, check_in_time, check_out_date, total_room_price)
--      VALUES (8, 7, CURRENT_DATE + 91, '14:00', CURRENT_DATE + 93, 3100.00);  (error, dates overlap)
--   B: ROLLBACK;
--
-- 4. READ COMMITTED and REPEATABLE READ
--   A: BEGIN ISOLATION LEVEL READ COMMITTED;       second time: REPEATABLE READ
--   A: SELECT unit_price FROM services WHERE service_id = 1;
--   B: UPDATE services SET unit_price = unit_price + 10 WHERE service_id = 1;
--   A: SELECT unit_price FROM services WHERE service_id = 1;
--      READ COMMITTED shows the new price, REPEATABLE READ still shows the old one
--   A: COMMIT;
