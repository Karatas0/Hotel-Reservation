# SBTÜ Hotel, Hotel Booking System

Team: Mehmet Yasin UZUN, Ömer Osman KARATAŞ

PostgreSQL 16, Python 3 (Flask, psycopg2), Bootstrap 5.

## Setup

You need Docker Desktop and Python 3.10 or newer. Run every command inside `03_Source_Code`.

1. Create the settings file. Then open `.env` and change `DB_PASSWORD` and `SECRET_KEY`.

   ```powershell
   Copy-Item .env.example .env
   ```

2. Start PostgreSQL.

   ```powershell
   docker compose up -d --wait
   ```

3. Create the tables and load the sample data. Running it again resets the data.

   ```powershell
   docker compose exec db psql -U hotel_app -d hotel -v ON_ERROR_STOP=1 -q -f /sql/01_schema_updated.sql -f /sql/02_seed.sql
   ```

4. Install the packages.

   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

5. Start the application and open http://127.0.0.1:5000

   ```powershell
   .venv\Scripts\python -m flask --app hotel run
   ```

## Demo accounts

All sample accounts use the password `Hotel2026!`.

| Role  | Email                      |
|-------|----------------------------|
| Admin | selin.aksoy@hotel.example  |
| Staff | omer.karatas@hotel.example |
| Guest | yasin.uzun@mail.example    |

## What each role can do

- Visitor (no account): see the home page, the free rooms and the prices, search by date
- Guest: register, search a room, book it, cancel it, see the invoice, change the profile
- Staff: book for a guest, check-in, add extra services, take the payment at check-out, change the room status, add a guest
- Admin: add, edit and delete room types, rooms, services and staff accounts, see the bookings and reports

## Files

| File                  | What it does                                          |
|-----------------------|-------------------------------------------------------|
| `hotel/__init__.py`   | Creates the application                               |
| `hotel/db.py`         | Connects to PostgreSQL, runs SQL, shows error messages |
| `hotel/auth.py`       | Login, register, logout and role check                |
| `hotel/admin.py`      | Admin pages                                           |
| `hotel/staff.py`      | Staff pages                                           |
| `hotel/guest.py`      | Guest pages                                           |
| `hotel/booking.py`    | Search, book, cancel, check-in, check-out             |
| `hotel/templates/`    | HTML pages                                            |
