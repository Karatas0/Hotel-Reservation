-- Hotel Booking System, demo data. start.py runs it after seed.sql.
-- It adds 10 guests and 60 bookings for the next 30 days, counted from the day of the setup.

SET client_min_messages = warning;

INSERT INTO users (full_name, email, password_hash, phone, role)
SELECT d.full_name, d.name || '@hotel.com', u.password_hash, d.phone, 'GUEST'
FROM (VALUES
    ('Ali Yildirim', 'ali', '+90 541 220 20 01'),
    ('Deniz Koc', 'deniz', '+90 541 220 20 02'),
    ('Selma Tas', 'selma', '+90 542 220 20 03'),
    ('Kaan Er', 'kaan', '+90 542 220 20 04'),
    ('Nil Acar', 'nil', '+90 543 220 20 05'),
    ('Mert Ozkan', 'mert', '+90 543 220 20 06'),
    ('Aylin Gul', 'aylin', '+90 544 220 20 07'),
    ('Umut Ak', 'umut', '+90 544 220 20 08'),
    ('Lena Fischer', 'lena', '+49 305550201'),
    ('Paul Martin', 'paul', '+33 15550202')
) AS d (full_name, name, phone)
JOIN users u ON u.email = 'admin@hotel.com';

INSERT INTO bookings
    (guest_id, room_id, check_in_date, check_in_time, check_out_date, total_room_price, preferences)
SELECT u.user_id, r.room_id, CURRENT_DATE + d.first_day, d.arrival::time, CURRENT_DATE + d.first_day + d.nights,
       rt.base_price * d.nights, d.preferences::jsonb
FROM (VALUES
    ('ayse', '402', 1, '15:00', 2, '{}'),
    ('ece', '401', 1, '12:00', 3, '{}'),
    ('tolga', '103', 1, '14:15', 1, '{}'),
    ('mert', '103', 2, '21:00', 4, '{}'),
    ('elif', '202', 2, '15:00', 1, '{}'),
    ('ali', '202', 3, '21:00', 2, '{}'),
    ('can', '107', 3, '14:30', 4, '{}'),
    ('emre', '106', 4, '22:10', 3, '{}'),
    ('paul', '104', 4, '18:20', 4, '{}'),
    ('umut', '001', 5, '13:30', 2, '{}'),
    ('hakan', '501', 5, '14:15', 3, '{}'),
    ('ece', '205', 6, '13:30', 2, '{}'),
    ('ali', '301', 6, '12:00', 3, '{}'),
    ('tolga', '105', 7, '18:20', 1, '{}'),
    ('gizem', '203', 7, '14:00', 4, '{"pet": true}'),
    ('tolga', '201', 8, '15:45', 4, '{}'),
    ('ayse', '102', 8, '15:00', 2, '{}'),
    ('ece', '107', 8, '14:00', 1, '{}'),
    ('irem', '101', 9, '14:15', 2, '{}'),
    ('anna', '401', 9, '14:00', 2, '{}'),
    ('burak', '104', 10, '16:30', 2, '{}'),
    ('mert', '103', 10, '13:30', 4, '{"pet": true}'),
    ('emre', '001', 11, '15:00', 1, '{}'),
    ('aylin', '101', 11, '17:15', 2, '{}'),
    ('can', '204', 12, '14:15', 3, '{}'),
    ('anna', '206', 12, '22:10', 1, '{}'),
    ('umut', '305', 13, '11:00', 4, '{}'),
    ('irem', '205', 13, '14:30', 2, '{}'),
    ('sofia', '105', 14, '20:15', 4, '{}'),
    ('burak', '101', 14, '14:00', 4, '{}'),
    ('deniz', '303', 15, '15:00', 3, '{}'),
    ('gizem', '202', 15, '19:35', 3, '{}'),
    ('paul', '205', 15, '16:30', 3, '{}'),
    ('zeynep', '304', 16, '13:30', 2, '{}'),
    ('ali', '001', 16, '23:20', 3, '{}'),
    ('tolga', '305', 17, '13:30', 2, '{}'),
    ('james', '103', 17, '14:15', 2, '{}'),
    ('paul', '107', 18, '18:20', 1, '{}'),
    ('serkan', '104', 18, '14:30', 2, '{}'),
    ('nil', '203', 19, '14:30', 2, '{}'),
    ('onur', '301', 19, '12:00', 2, '{}'),
    ('lena', '204', 20, '12:00', 1, '{}'),
    ('kaan', '501', 20, '16:10', 3, '{}'),
    ('james', '001', 21, '12:00', 2, '{}'),
    ('selma', '102', 21, '16:10', 4, '{}'),
    ('elif', '203', 22, '15:00', 3, '{}'),
    ('fatma', '106', 22, '15:00', 3, '{}'),
    ('aylin', '204', 22, '22:10', 2, '{}'),
    ('merve', '001', 23, '14:00', 3, '{}'),
    ('emre', '302', 23, '16:10', 3, '{"pet": true}'),
    ('ali', '401', 24, '20:15', 2, '{}'),
    ('burak', '501', 24, '14:00', 2, '{"pet": true}'),
    ('sofia', '303', 25, '14:00', 3, '{}'),
    ('selma', '103', 25, '21:00', 2, '{}'),
    ('can', '203', 26, '19:00', 1, '{"pet": true}'),
    ('james', '201', 26, '14:15', 4, '{}'),
    ('deniz', '205', 27, '14:00', 2, '{}'),
    ('fatma', '204', 27, '17:40', 3, '{}'),
    ('aylin', '104', 28, '21:30', 2, '{}'),
    ('elif', '304', 28, '14:00', 1, '{"pet": true}')
) AS d (guest, room_number, first_day, arrival, nights, preferences)
JOIN users u ON u.email = d.guest || '@hotel.com'
JOIN rooms r ON r.room_number = d.room_number
JOIN room_types rt ON rt.room_type_id = r.room_type_id
ORDER BY d.first_day, d.room_number;
