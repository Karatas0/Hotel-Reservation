# SBTÜ Hotel, Hotel Booking System

Team: Mehmet Yasin UZUN, Ömer Osman KARATAŞ

PostgreSQL 16, Python 3 (Flask, psycopg2), Bootstrap 5.

## Setup

You need Docker Desktop and Python 3.10 or newer. Run every command inside `03_Source_Code`.

1. Create the settings file. Then open `.env` and change the three passwords and `SECRET_KEY`.

   ```powershell
   Copy-Item .env.example .env
   ```

2. Start PostgreSQL.

   ```powershell
   docker compose up -d --wait
   ```

3. Create the tables, the sample data, the views, the indexes and the roles. Running it again resets the data.

   ```powershell
   docker compose exec db psql -U postgres -d hotel -v ON_ERROR_STOP=1 -q -f /sql/schema.sql -f /sql/seed.sql -f /sql/views_procedures_triggers.sql -f /sql/indexes_and_rbac.sql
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

## Tests

Transaction tests. Run them right after step 3. They do not change the data.

```powershell
docker compose exec db psql -U postgres -d hotel -f /sql/transactions_test.sql
```

Index test. It uses a second database with 200000 extra bookings.

```powershell
docker compose exec db createdb -U postgres hotel_test
docker compose exec db psql -U postgres -d hotel_test -v ON_ERROR_STOP=1 -q -f /sql/schema.sql -f /sql/seed.sql -f /sql/views_procedures_triggers.sql -f /sql/indexes_and_rbac.sql
docker compose exec db psql -U postgres -d hotel_test -f /sql/performance_test.sql
```

DuckDB comparison. It reads `hotel_test`, so run the index test first.

```powershell
.venv\Scripts\python -m pip install -r ..\02_Analytics_DuckDB\requirements.txt
.venv\Scripts\python ..\02_Analytics_DuckDB\analytics.py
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
- Guest: register, search a room, book it with preferences, cancel it, see the invoice, change the profile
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
