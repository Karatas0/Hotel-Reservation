-- Hotel Booking System, demo data. start.py runs it after seed.sql.
-- It adds 10 guests and 60 bookings for the next 30 days, counted from the day of the setup.

SET client_min_messages = warning;

INSERT INTO users (full_name, email, password_hash, phone, role)
SELECT d.full_name, d.name || '@hotel.com', u.password_hash, d.phone, 'GUEST'
FROM (VALUES
    ('Ali Yildirim', 'ali', '0 541 220 20 01'),
    ('Deniz Koc', 'deniz', '0 541 220 20 02'),
    ('Selma Tas', 'selma', '0 542 220 20 03'),
    ('Kaan Er', 'kaan', '0 542 220 20 04'),
    ('Nil Acar', 'nil', '0 543 220 20 05'),
    ('Mert Ozkan', 'mert', '0 543 220 20 06'),
    ('Aylin Gul', 'aylin', '0 544 220 20 07'),
    ('Umut Ak', 'umut', '0 544 220 20 08'),
    ('Lena Fischer', 'lena', '+49305550201'),
    ('Paul Martin', 'paul', '+3315550202')
) AS d (full_name, name, phone)
JOIN users u ON u.email = 'admin@hotel.com';

INSERT INTO bookings (guest_id, room_id, check_in_date, check_out_date, total_room_price, preferences)
SELECT u.user_id, r.room_id, CURRENT_DATE + d.first_day, CURRENT_DATE + d.first_day + d.nights,
       rt.base_price * d.nights, d.preferences::jsonb
FROM (VALUES
    ('ayse', '402', 1, 2, '{}'),
    ('ece', '401', 1, 3, '{"arrival": {"time": "15:30"}}'),
    ('tolga', '103', 1, 1, '{}'),
    ('mert', '103', 2, 4, '{}'),
    ('elif', '202', 2, 1, '{}'),
    ('ali', '202', 3, 2, '{"arrival": {"time": "15:30"}}'),
    ('can', '107', 3, 4, '{}'),
    ('emre', '106', 4, 3, '{}'),
    ('paul', '104', 4, 4, '{}'),
    ('umut', '001', 5, 2, '{}'),
    ('hakan', '501', 5, 3, '{"arrival": {"time": "15:30"}}'),
    ('ece', '205', 6, 2, '{}'),
    ('ali', '301', 6, 3, '{}'),
    ('tolga', '105', 7, 1, '{}'),
    ('gizem', '203', 7, 4, '{"pet": true}'),
    ('tolga', '201', 8, 4, '{}'),
    ('ayse', '102', 8, 2, '{"arrival": {"time": "22:00"}}'),
    ('ece', '107', 8, 1, '{}'),
    ('irem', '101', 9, 2, '{}'),
    ('anna', '401', 9, 2, '{"arrival": {"time": "22:00"}}'),
    ('burak', '104', 10, 2, '{}'),
    ('mert', '103', 10, 4, '{"pet": true}'),
    ('emre', '001', 11, 1, '{"arrival": {"time": "15:30"}}'),
    ('aylin', '101', 11, 2, '{}'),
    ('can', '204', 12, 3, '{}'),
    ('anna', '206', 12, 1, '{}'),
    ('umut', '305', 13, 4, '{}'),
    ('irem', '205', 13, 2, '{}'),
    ('sofia', '105', 14, 4, '{}'),
    ('burak', '101', 14, 4, '{}'),
    ('deniz', '303', 15, 3, '{}'),
    ('gizem', '202', 15, 3, '{}'),
    ('paul', '205', 15, 3, '{}'),
    ('zeynep', '304', 16, 2, '{}'),
    ('ali', '001', 16, 3, '{}'),
    ('tolga', '305', 17, 2, '{}'),
    ('james', '103', 17, 2, '{}'),
    ('paul', '107', 18, 1, '{}'),
    ('serkan', '104', 18, 2, '{}'),
    ('nil', '203', 19, 2, '{}'),
    ('onur', '301', 19, 2, '{}'),
    ('lena', '204', 20, 1, '{}'),
    ('kaan', '501', 20, 3, '{}'),
    ('james', '001', 21, 2, '{}'),
    ('selma', '102', 21, 4, '{"arrival": {"time": "15:30"}}'),
    ('elif', '203', 22, 3, '{"arrival": {"time": "22:00"}}'),
    ('fatma', '106', 22, 3, '{}'),
    ('aylin', '204', 22, 2, '{}'),
    ('merve', '001', 23, 3, '{"arrival": {"time": "22:00"}}'),
    ('emre', '302', 23, 3, '{"pet": true}'),
    ('ali', '401', 24, 2, '{}'),
    ('burak', '501', 24, 2, '{"pet": true}'),
    ('sofia', '303', 25, 3, '{}'),
    ('selma', '103', 25, 2, '{}'),
    ('can', '203', 26, 1, '{"pet": true}'),
    ('james', '201', 26, 4, '{}'),
    ('deniz', '205', 27, 2, '{}'),
    ('fatma', '204', 27, 3, '{"arrival": {"time": "15:30"}}'),
    ('aylin', '104', 28, 2, '{}'),
    ('elif', '304', 28, 1, '{"pet": true}')
) AS d (guest, room_number, first_day, nights, preferences)
JOIN users u ON u.email = d.guest || '@hotel.com'
JOIN rooms r ON r.room_number = d.room_number
JOIN room_types rt ON rt.room_type_id = r.room_type_id
ORDER BY d.first_day, d.room_number;
