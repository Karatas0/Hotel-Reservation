-- Hotel Booking System: indexes and database roles. Run after views_procedures_triggers.sql.
-- Run it with psql, not with pgAdmin: \getenv is a psql command and reads the passwords.

-- INDEXES

CREATE INDEX IF NOT EXISTS idx_rooms_type ON rooms (room_type_id);
CREATE INDEX IF NOT EXISTS idx_bookings_guest ON bookings (guest_id);
CREATE INDEX IF NOT EXISTS idx_bookings_room ON bookings (room_id);
CREATE INDEX IF NOT EXISTS idx_bookings_check_in ON bookings (check_in_date);
CREATE INDEX IF NOT EXISTS idx_bookings_preferences ON bookings USING gin (preferences);
CREATE INDEX IF NOT EXISTS idx_booking_services_booking ON booking_services (booking_id);
CREATE INDEX IF NOT EXISTS idx_booking_services_service ON booking_services (service_id);
CREATE INDEX IF NOT EXISTS idx_payments_staff ON payments (processed_by);
CREATE INDEX IF NOT EXISTS idx_history_booking ON booking_history (booking_id);

-- ROLES
-- postgres       : owner, creates and changes the tables
-- hotel_app      : used by the website, only reads and writes rows
-- hotel_readonly : used for DuckDB and read-only queries, cannot see the users table

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'hotel_app') THEN
        CREATE ROLE hotel_app LOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'hotel_readonly') THEN
        CREATE ROLE hotel_readonly LOGIN;
    END IF;
END;
$$;

-- The passwords come from the .env file
\getenv app_password DB_PASSWORD
\getenv readonly_password READONLY_PASSWORD
ALTER ROLE hotel_app PASSWORD :'app_password';
ALTER ROLE hotel_readonly PASSWORD :'readonly_password';

-- One transaction, so an open website never loses its rights in between
BEGIN;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC, hotel_app, hotel_readonly;
REVOKE ALL ON PROCEDURE check_out_booking FROM PUBLIC;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO hotel_app;
GRANT INSERT, UPDATE, DELETE ON users, room_types, rooms, services, booking_services TO hotel_app;
GRANT INSERT, UPDATE ON bookings TO hotel_app;
GRANT INSERT ON payments, booking_history TO hotel_app;
GRANT EXECUTE ON PROCEDURE check_out_booking TO hotel_app;

GRANT SELECT ON bookings, rooms, room_types, services, booking_services, payments TO hotel_readonly;
GRANT SELECT ON monthly_revenue, service_ranking TO hotel_readonly;

COMMIT;
