-- Hotel Booking System, final schema (PostgreSQL 16)
-- Team: Mehmet Yasin UZUN, Ömer Osman KARATAŞ

SET client_min_messages = warning;

DROP TABLE IF EXISTS booking_history CASCADE;
DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS booking_services CASCADE;
DROP TABLE IF EXISTS bookings CASCADE;
DROP TABLE IF EXISTS services CASCADE;
DROP TABLE IF EXISTS rooms CASCADE;
DROP TABLE IF EXISTS room_types CASCADE;
DROP TABLE IF EXISTS users CASCADE;

CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE users (
    user_id        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name      VARCHAR(100) NOT NULL CHECK (full_name ~ '^[A-Za-zÀ-ž]+([ .''-]+[A-Za-zÀ-ž]+)+$'),
    email          VARCHAR(120) NOT NULL UNIQUE CHECK (email ~ '^[a-z0-9._+-]+@([a-z0-9-]+\.)+[a-z]{2,}$'),
    password_hash  VARCHAR(255) NOT NULL,
    phone          VARCHAR(20)  NOT NULL
                   CONSTRAINT phone_with_country_code
                   CHECK (phone ~ '^(\+90 5[0-9]{2} [0-9]{3} [0-9]{2} [0-9]{2}|\+(?!90 )[1-9][0-9]{0,3} [0-9]{6,12})$'),
    role           VARCHAR(10)  NOT NULL DEFAULT 'GUEST' CHECK (role IN ('ADMIN', 'STAFF', 'GUEST'))
);

CREATE TABLE room_types (
    room_type_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type_name      VARCHAR(50)   NOT NULL UNIQUE CHECK (type_name ~ '^[A-Za-zÀ-ž][A-Za-zÀ-ž0-9 ().,&-]+$'),
    base_price     DECIMAL(10,2) NOT NULL CHECK (base_price BETWEEN 0.01 AND 100000),
    capacity       SMALLINT      NOT NULL CHECK (capacity BETWEEN 1 AND 20),
    description    TEXT          CHECK (length(description) <= 200)
);

CREATE TABLE rooms (
    room_id        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    room_type_id   INTEGER     NOT NULL REFERENCES room_types ON DELETE RESTRICT ON UPDATE CASCADE,
    room_number    VARCHAR(10) NOT NULL UNIQUE CHECK (room_number ~ '^[0-9]{3,4}$'),
    floor          SMALLINT    NOT NULL CHECK (floor BETWEEN 0 AND 20),
    status         VARCHAR(12) NOT NULL DEFAULT 'AVAILABLE'
                   CHECK (status IN ('AVAILABLE', 'OCCUPIED', 'CLEANING', 'MAINTENANCE'))
);

CREATE TABLE bookings (
    booking_id        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    guest_id          INTEGER       NOT NULL REFERENCES users ON DELETE RESTRICT ON UPDATE CASCADE,
    room_id           INTEGER       NOT NULL REFERENCES rooms ON DELETE RESTRICT ON UPDATE CASCADE,
    check_in_date     DATE          NOT NULL,
    check_in_time     TIME          NOT NULL,
    check_out_date    DATE          NOT NULL,
    total_room_price  DECIMAL(10,2) NOT NULL CHECK (total_room_price >= 0),
    booking_status    VARCHAR(12)   NOT NULL DEFAULT 'CONFIRMED'
                      CHECK (booking_status IN ('CONFIRMED', 'CHECKED_IN', 'CHECKED_OUT', 'CANCELLED')),
    preferences       JSONB         NOT NULL DEFAULT '{}',
    CHECK (check_out_date > check_in_date),
    CONSTRAINT no_double_booking EXCLUDE USING gist (
        room_id WITH =,
        tsrange(check_in_date + check_in_time, check_out_date + check_in_time) WITH &&
    ) WHERE (booking_status IN ('CONFIRMED', 'CHECKED_IN'))
);

CREATE TABLE services (
    service_id     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    service_name   VARCHAR(60)   NOT NULL UNIQUE CHECK (service_name ~ '^[A-Za-zÀ-ž][A-Za-zÀ-ž0-9 ().,&-]+$'),
    unit_price     DECIMAL(10,2) NOT NULL CHECK (unit_price BETWEEN 0 AND 100000),
    is_active      BOOLEAN       NOT NULL DEFAULT TRUE
);

CREATE TABLE booking_services (
    booking_service_id     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    booking_id             INTEGER       NOT NULL REFERENCES bookings ON DELETE CASCADE ON UPDATE CASCADE,
    service_id             INTEGER       NOT NULL REFERENCES services ON DELETE RESTRICT ON UPDATE CASCADE,
    quantity               SMALLINT      NOT NULL DEFAULT 1 CHECK (quantity BETWEEN 1 AND 100),
    unit_price_at_booking  DECIMAL(10,2) NOT NULL CHECK (unit_price_at_booking >= 0)
);

CREATE TABLE payments (
    payment_id      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    booking_id      INTEGER       NOT NULL UNIQUE REFERENCES bookings ON DELETE RESTRICT ON UPDATE CASCADE,
    processed_by    INTEGER       REFERENCES users ON DELETE SET NULL ON UPDATE CASCADE,
    amount          DECIMAL(10,2) NOT NULL CHECK (amount > 0),
    payment_method  VARCHAR(10)   NOT NULL CHECK (payment_method IN ('CASH', 'CARD')),
    payment_date    TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE booking_history (
    history_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    booking_id   INTEGER     NOT NULL REFERENCES bookings ON DELETE CASCADE ON UPDATE CASCADE,
    old_status   VARCHAR(12),
    new_status   VARCHAR(12) NOT NULL,
    changed_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
