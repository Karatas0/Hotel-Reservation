# SBTÜ Hotel, Hotel Booking System

Team: Mehmet Yasin UZUN, Ömer Osman KARATAŞ

PostgreSQL 16, Python 3 (Flask, psycopg2), Bootstrap 5.

## Run

You need Docker Desktop and Python 3.10 or newer. Open a terminal inside `03_Source_Code` and run:

```powershell
python start.py
```

The website opens at http://127.0.0.1:5000. Use the same command every time. Your bookings are kept.

If the website is already open in another window, the new one closes it and takes its place. If another program uses port 5000, `start.py` takes the next free port and prints it.

| Step | What `start.py` does |
|------|----------------------|
| 1. Settings | Creates `.env` with random passwords, if there is no `.env` |
| 2. Database | Starts Docker Desktop if it is closed, then PostgreSQL. The first time it also creates the tables, the sample data, the views, the indexes and the roles |
| 3. Python packages | Creates `.venv` and installs `requirements.txt` |
| 4. Website | Starts Flask and opens the browser |

To delete your changes and get fresh sample data from today on:

```powershell
python start.py --reset
```

To stop, press `Ctrl+C`. The database stops with `docker compose stop`.

## Public address

The same command also opens the website to the internet with Cloudflare Tunnel. On Windows, `start.py` downloads `cloudflared.exe` the first time. On Mac and Linux, [install cloudflared](https://github.com/cloudflare/cloudflared/releases) first. The database and the website still run on this computer.

Cloudflare gives temporary addresses, and some of them start late. So `start.py` asks for 3 addresses at the same time. The first one that works is printed as `PUBLIC ADDRESS` and opens in the browser. The other two stay open as spares. This can take 2 minutes or more than 10, so start early.

If you run `start.py` again without `Ctrl+C`, the addresses stay the same. To close the website and the addresses, press `Ctrl+C` in the window of `start.py`. If you only close the window, the addresses stay open in the background until the next `Ctrl+C` or `python start.py --local`.

Everybody who has the address and the password can log in. To open the website only on this computer:

```powershell
python start.py --local
```

## Tests

Transaction tests. Run them after `python start.py --reset`. The file runs parts 1 and 2 and rolls them back. Parts 3 and 4 need two windows and are typed by hand. They save data, so run `--reset` after them.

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

**The password of every account is `12345678`.**

| Role | Name | Email |
|------|------|-------|
| Admin | Selin Aksoy | `admin@hotel.com` |
| Admin | Murat Eren | `murat@hotel.com` |
| Staff | Omer Karatas | `omer@hotel.com` |
| Staff | Derya Yildiz | `derya@hotel.com` |
| Staff | Kerem Acar | `kerem@hotel.com` |
| Staff | Buse Tan | `buse@hotel.com` |
| Guest | Mehmet Yasin Uzun | `yasin@hotel.com` |
| Guest | Ayse Demir | `ayse@hotel.com` |

The other guests are also `name@hotel.com`: can, zeynep, emre, elif, burak, fatma, hakan, ece, anna, james, sofia, serkan, gizem, tolga, merve, onur, irem, ali, deniz, selma, kaan, nil, mert, aylin, umut, lena, paul.

- The admin accounts come with the setup, in `seed.sql`. There is no page that creates an admin.
- The admin creates the staff accounts on the **Staff** page.
- Everybody who registers on the website is a guest. A guest account cannot be changed to a staff account.

## Demo data

The setup adds past bookings, today's arrivals and 60 bookings for the next 30 days, counted from the day of the setup (`demo_data.sql`). To move them to today again, run `python start.py --reset`. This deletes the bookings and accounts you added.

## Form rules

The browser, the application and the database check the same rules.

| Field | Rule |
|-------|------|
| Name | Name and surname, only letters |
| Email | `name@mail.com`, unique |
| Phone | Country and number. It is saved with the country code: `+90 5xx xxx xx xx` or `+49 15112345678` |
| Password | 8 to 64 characters, no spaces. At least one capital letter, one small letter, one number and one special character |
| Check-in time | Required. Check-out is at the same time |
| Room number | 3 or 4 digits, unique |
| Room type and service name | Starts with a letter, unique |

All of them are required. The patterns are in `RULES` in `hotel/auth.py` and in the `CHECK` lines of `schema.sql`.

Passwords are saved as a hash, so the database cannot check them. The browser and `hotel/auth.py` check them when an account is made or a password is changed. The login page only compares the password, so the demo password `12345678` works.

## Days and price

One day is 24 hours. Tuesday 10:00 to Thursday 10:00 is 2 days. The guest only chooses the check-in time, and check-out is at the same time on the last day. The table keeps one time column, check_in_time, because the check-out time is never different.

If the guest leaves later, a new day starts and one more day is added. The booking_invoices view calculates it when staff do the check-out, and the invoice shows it as Late check-out. Every line of the invoice shows its calculation, for example 3 days × 1,950 TL.

Two bookings of the same room are compared with date and time. If check-out is at 11:30, the next guest can book from 11:30 on the same day, but not from 10:00.

## What each role can do

- Visitor (no account): see the home page, the free rooms and the prices, search by date
- Guest: register, search a room, book it with a check-in time, cancel it, see the invoice, change the profile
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
| `hotel/booking.py`    | Free rooms as JSON (`/api/rooms`), book, cancel, check-in, check-out |
| `hotel/static/rooms.js` | Gets the free rooms with `fetch` and draws the hotel |
| `hotel/static/stay.js` | Moves check-out to the next day when check-in is changed |
| `hotel/static/phone.js` | Formats the phone number for the chosen country |
| `hotel/countries.py` | Countries and their phone codes |
| `hotel/templates/`    | HTML pages                                            |
