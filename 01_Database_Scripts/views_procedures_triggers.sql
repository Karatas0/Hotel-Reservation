-- Hotel Booking System: views, procedure and trigger. Run after seed.sql.

-- VIEWS

CREATE OR REPLACE VIEW booking_invoices AS
WITH service_totals AS (
    SELECT booking_id, SUM(quantity * unit_price_at_booking) AS service_total
    FROM booking_services
    GROUP BY booking_id
),
stays AS (
    SELECT b.booking_id,
           b.check_out_date - b.check_in_date AS days,
           (b.total_room_price / (b.check_out_date - b.check_in_date))::DECIMAL(10,2) AS day_price,
           CASE WHEN b.booking_status IN ('CHECKED_IN', 'CHECKED_OUT')
                THEN GREATEST(0, CEIL(EXTRACT(EPOCH FROM COALESCE(p.payment_date, now())
                                                         - (b.check_out_date + b.check_in_time)) / 86400))::INTEGER
                ELSE 0 END AS late_days,
           p.payment_method,
           p.payment_date
    FROM bookings b
    LEFT JOIN payments p ON p.booking_id = b.booking_id
)
SELECT b.booking_id,
       st.days,
       st.day_price,
       b.total_room_price,
       st.late_days,
       st.late_days * st.day_price AS late_fee,
       COALESCE(s.service_total, 0) AS service_total,
       b.total_room_price + st.late_days * st.day_price + COALESCE(s.service_total, 0) AS total,
       st.payment_method,
       st.payment_date
FROM bookings b
JOIN stays st ON st.booking_id = b.booking_id
LEFT JOIN service_totals s ON s.booking_id = b.booking_id;

CREATE OR REPLACE VIEW front_desk_today AS
SELECT b.booking_id,
       u.full_name,
       r.room_number,
       CASE WHEN b.booking_status = 'CONFIRMED' THEN 'Arrival'
            WHEN b.check_out_date + b.check_in_time < LOCALTIMESTAMP THEN 'Late'
            ELSE 'Departure' END AS type,
       b.check_in_time AS time,
       b.preferences ->> 'pet' AS pet,
       i.total
FROM bookings b
JOIN users u ON u.user_id = b.guest_id
JOIN rooms r ON r.room_id = b.room_id
JOIN booking_invoices i ON i.booking_id = b.booking_id
WHERE (b.booking_status = 'CONFIRMED' AND b.check_in_date <= CURRENT_DATE AND b.check_out_date > CURRENT_DATE)
   OR (b.booking_status = 'CHECKED_IN' AND b.check_out_date <= CURRENT_DATE);

CREATE OR REPLACE VIEW monthly_revenue AS
WITH months AS (
    SELECT TO_CHAR(payment_date, 'YYYY-MM') AS month, COUNT(*) AS payments, SUM(amount) AS revenue
    FROM payments
    GROUP BY TO_CHAR(payment_date, 'YYYY-MM')
)
SELECT month, payments, revenue, SUM(revenue) OVER (ORDER BY month) AS running_total
FROM months;

CREATE OR REPLACE VIEW service_ranking AS
SELECT RANK() OVER (ORDER BY SUM(bs.quantity) DESC) AS place,
       s.service_name,
       SUM(bs.quantity) AS quantity,
       SUM(bs.quantity * bs.unit_price_at_booking) AS revenue
FROM booking_services bs
JOIN services s ON s.service_id = bs.service_id
JOIN bookings b ON b.booking_id = bs.booking_id
WHERE b.booking_status <> 'CANCELLED'
GROUP BY s.service_name
HAVING SUM(bs.quantity) >= 3;

CREATE OR REPLACE VIEW guest_last_booking AS
SELECT full_name, email, phone, check_in_date, booking_status
FROM (
    SELECT u.full_name, u.email, u.phone, b.check_in_date, b.booking_status,
           ROW_NUMBER() OVER (PARTITION BY u.user_id ORDER BY b.check_in_date DESC) AS row_no
    FROM users u
    LEFT JOIN bookings b ON b.guest_id = u.user_id
    WHERE u.role = 'GUEST'
) guest_bookings
WHERE row_no = 1;

-- PROCEDURE: payment, booking status and room status in one step

CREATE OR REPLACE PROCEDURE check_out_booking(p_booking_id INTEGER, p_staff_id INTEGER, p_method VARCHAR)
LANGUAGE plpgsql
AS $$
DECLARE
    v_room_id INTEGER;
    v_total   DECIMAL(10,2);
BEGIN
    SELECT room_id INTO v_room_id
    FROM bookings
    WHERE booking_id = p_booking_id AND booking_status = 'CHECKED_IN'
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Booking % is not checked in', p_booking_id;
    END IF;

    SELECT total INTO v_total FROM booking_invoices WHERE booking_id = p_booking_id;

    INSERT INTO payments (booking_id, processed_by, amount, payment_method)
    VALUES (p_booking_id, p_staff_id, v_total, p_method);

    UPDATE bookings SET booking_status = 'CHECKED_OUT' WHERE booking_id = p_booking_id;
    UPDATE rooms SET status = 'CLEANING' WHERE room_id = v_room_id;
END;
$$;

-- TRIGGER: every status change of a booking is written to booking_history

CREATE OR REPLACE FUNCTION log_booking_status()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO booking_history (booking_id, new_status)
        VALUES (NEW.booking_id, NEW.booking_status);
    ELSIF OLD.booking_status <> NEW.booking_status THEN
        INSERT INTO booking_history (booking_id, old_status, new_status)
        VALUES (NEW.booking_id, OLD.booking_status, NEW.booking_status);
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER booking_status_log
AFTER INSERT OR UPDATE ON bookings
FOR EACH ROW EXECUTE FUNCTION log_booking_status();
