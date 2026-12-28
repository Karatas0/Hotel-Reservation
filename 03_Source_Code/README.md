# SBTÜ Hotel, Hotel Booking System

Team: Mehmet Yasin UZUN, Ömer Osman KARATAŞ

PostgreSQL 16, Python 3 (Flask, psycopg2), Bootstrap 5.

## Run

You need Docker Desktop and Python 3.10 or newer. Open a terminal inside `03_Source_Code` and run:

```powershell
python start.py
```

The website opens at http://127.0.0.1:5000. Use the same command every time. Your bookings are kept.

| Step | What `start.py` does |
|------|----------------------|
| 1. Settings | Creates `.env` with random passwords, if there is no `.env` |
| 2. Database | Starts Docker Desktop if it is closed, then PostgreSQL. The first time it also creates the tables, the sample data, the views, the indexes and the roles |
| 3. Python packages | Creates `.venv` and installs `requirements.txt` |
| 4. Website | Starts Flask and opens the browser |

To delete your changes and get fresh sample data for today:

```powershell
python start.py --reset
```

To stop, press `Ctrl+C`. The database stops with `docker compose stop`.

## Tests

Transaction tests. Run them after `python start.py --reset`. They do not change the data.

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
| `start.py`            | Starts everything with one command                    |
| `hotel/__init__.py`   | Creates the application                               |
| `hotel/db.py`         | Connects to PostgreSQL, runs SQL, shows error messages |
| `hotel/auth.py`       | Login, register, logout and role check                |
| `hotel/admin.py`      | Admin pages                                           |
| `hotel/staff.py`      | Staff pages                                           |
| `hotel/guest.py`      | Guest pages                                           |
| `hotel/booking.py`    | Search, book, cancel, check-in, check-out             |
| `hotel/templates/`    | HTML pages                                            |
