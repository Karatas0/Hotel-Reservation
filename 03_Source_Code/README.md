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

The other guests are also `name@hotel.com`: can, zeynep, emre, elif, burak, fatma, hakan, ece, anna, james, sofia, serkan, gizem, tolga, merve, onur, irem.

- The admin accounts come with the setup, in `02_seed.sql`. There is no page that creates an admin.
- The admin creates the staff accounts on the **Staff** page.
- Everybody who registers on the website is a guest. A guest account cannot be changed to a staff account.

## Form rules

The browser, the application and the database check the same rules.

| Field | Rule |
|-------|------|
| Name | Name and surname, only letters |
| Email | `name@mail.com`, unique |
| Phone | `0 5xx xxx xx xx`. The spaces are added while typing. Foreign numbers start with `+` and the country code |
| Password | 8 to 64 characters, no spaces. At least one capital letter, one small letter, one number and one special character |
| Room number | 3 or 4 digits, unique |
| Room type and service name | Starts with a letter, unique |

All of them are required. The patterns are in `RULES` in `hotel/auth.py` and in the `CHECK` lines of `01_schema_updated.sql`.

Passwords are saved as a hash, so the database cannot check them. The browser and `hotel/auth.py` check them when an account is made or a password is changed. The login page only compares the password, so the demo password `12345678` works.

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
| `hotel/static/phone.js` | Adds the spaces to the phone number while typing |
