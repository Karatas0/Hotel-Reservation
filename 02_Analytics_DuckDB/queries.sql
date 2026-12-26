-- The same two queries run in PostgreSQL and in DuckDB.

-- name: Monthly revenue and change from the month before
WITH months AS (
    SELECT DATE_TRUNC('month', check_in_date) AS month, SUM(total_room_price) AS revenue
    FROM bookings
    WHERE booking_status <> 'CANCELLED'
    GROUP BY DATE_TRUNC('month', check_in_date)
)
SELECT CAST(month AS DATE) AS month, revenue, revenue - LAG(revenue) OVER (ORDER BY month) AS change
FROM months
ORDER BY month;

-- name: Bookings, nights and revenue by room type
SELECT COALESCE(rt.type_name, 'ALL ROOMS') AS type_name,
       COUNT(*) AS bookings,
       SUM(b.check_out_date - b.check_in_date) AS nights,
       SUM(b.total_room_price) AS revenue
FROM bookings b
JOIN rooms r ON r.room_id = b.room_id
JOIN room_types rt ON rt.room_type_id = r.room_type_id
WHERE b.booking_status <> 'CANCELLED'
GROUP BY ROLLUP (rt.type_name)
ORDER BY revenue DESC;
