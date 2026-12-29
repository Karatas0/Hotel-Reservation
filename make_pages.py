import json
import re
import sys
from collections import deque
from datetime import date, datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv

source, output = Path(sys.argv[1]), Path(__file__).parent
load_dotenv(source / ".env")
sys.path.insert(0, str(source))

from hotel import create_app, db

PASSWORD = "12345678"
VERSION = datetime.now().strftime("%Y%m%d%H%M")
ACCOUNTS = {
    "guest": ("yasin@hotel.com", "my-bookings.html"),
    "staff": ("omer@hotel.com", "front-desk.html"),
    "admin": ("admin@hotel.com", "rooms.html"),
}
SITE_NAMES = {"Selin Aksoy": "Mehmet Kul"}
EMPTY_DAYS = [str(date.today() + timedelta(days=days)) for days in (300, 301)]

app = create_app()


def file_name(url, folder):
    path, _, query = url.partition("?")
    if path == "/":
        return ACCOUNTS[folder][1] if folder else "index.html"
    name = path.strip("/").removeprefix("admin/")
    name = re.sub(r"^bookings/(\d+)$", r"booking-\1", name)
    if path != "/search" and query:
        key, value = query.split("=")
        name += {"edit": f"-edit-{value}", "pet": "-pet", "month": f"-{value}"}[key]
    return name + ".html"


def make_static(html, folder):
    up = "../" if folder else ""
    links = []

    def change_link(match):
        url = match[1].replace("&amp;", "&")
        links.append(url)
        return f'href="{file_name(url, folder)}"'

    for name, site_name in SITE_NAMES.items():
        html = html.replace(name, site_name)
    data = f'<script src="{up}data.js?v={VERSION}"></script>\n'
    html = re.sub(r'"/static/([^"]+)"', rf'"{up}static/\1?v={VERSION}"', html)
    rooms_script = f'<script src="{up}static/rooms.js?v={VERSION}"></script>'
    has_plan = rooms_script in html
    html = html.replace(rooms_script, f'{data}<script src="{up}api.js?v={VERSION}"></script>\n{rooms_script}')
    html = html.replace('method="post" action="/logout"', f'action="{up}index.html"')
    html = html.replace('method="post" action="/login"', 'id="login" method="post"')
    html = html.replace('action="/search"', 'action="search.html"')
    html = html.replace('<form class="d-flex gap-2 mb-3" method="get">', '<form id="report" class="d-flex gap-2 mb-3">')
    html = re.sub(r'\s+action="/[^"]*"', "", html)
    html = re.sub(r'href="(/[^"]*)"', change_link, html)
    if 'id="login"' in html:
        buttons = "".join(
            f'\n      <button class="btn btn-outline-secondary" type="button" data-email="{email}">{role.title()}</button>'
            for role, (email, page) in ACCOUNTS.items()
        )
        html = html.replace(
            "</form>",
            f'</form>\n    <p class="mt-3 mb-2">Or open the site with a sample account:</p>\n    <div class="d-flex gap-2">{buttons}\n    </div>',
            1,
        )
    scripts = ("" if has_plan else data) + f'<script src="{up}site.js?v={VERSION}"></script>\n</body>'
    html = html.replace("</head>", f'  <link rel="stylesheet" href="{up}phone.css">\n</head>')
    return html.replace("</body>", scripts), links


def save_pages(folder, first_urls):
    client = app.test_client()
    if folder:
        client.post("/login", data={"email": ACCOUNTS[folder][0], "password": PASSWORD})
    waiting, seen = deque(first_urls), set()
    while waiting:
        url = waiting.popleft()
        name = file_name(url, folder)
        if name in seen or (url == "/" and folder):
            continue
        seen.add(name)
        response = client.get(url)
        if response.status_code != 200:
            raise SystemExit(f"{folder} {url} returned {response.status_code}")
        html, links = make_static(response.text, folder)
        target = output / folder / name
        target.parent.mkdir(exist_ok=True)
        target.write_text(html, encoding="utf-8", newline="\n")
        waiting.extend(links)
    print(folder or "visitor", len(seen))


with app.app_context():
    booked = db.fetch_all(
        """SELECT r.room_number,
                  TO_CHAR(b.check_in_date + b.check_in_time, 'YYYY-MM-DD HH24:MI') AS check_in,
                  TO_CHAR(b.check_out_date + b.check_in_time, 'YYYY-MM-DD HH24:MI') AS check_out
           FROM bookings b
           JOIN rooms r ON r.room_id = b.room_id
           WHERE b.booking_status IN ('CONFIRMED', 'CHECKED_IN')
           ORDER BY r.room_number, b.check_in_date"""
    )
    months = db.fetch_all("SELECT DISTINCT TO_CHAR(check_in_date, 'YYYY-MM') AS month FROM bookings ORDER BY month")

rooms = app.test_client().get(
    "/api/rooms",
    query_string={"check_in": EMPTY_DAYS[0], "check_in_time": "14:00", "check_out": EMPTY_DAYS[1], "people": 1},
).get_json()["rooms"]
report_months = [row["month"] for row in months]
for folder in ACCOUNTS:
    for old_page in (output / folder).glob("*.html"):
        old_page.unlink()

save_pages("", ["/"])
save_pages("guest", ["/my-bookings"])
save_pages("staff", ["/front-desk"])
save_pages("admin", ["/admin/rooms"] + [f"/admin/reports?month={month}" for month in report_months])

data = {
    "samplePassword": PASSWORD,
    "startPages": {email: f"{role}/{page}" for role, (email, page) in ACCOUNTS.items()},
    "reportMonths": report_months,
    "allRooms": rooms,
    "bookedDates": [[str(value) for value in row.values()] for row in booked],
}
(output / "data.js").write_text(
    "".join(f"const {name} = {json.dumps(value)};\n" for name, value in data.items()), encoding="utf-8", newline="\n"
)

with app.test_request_context():
    missing_page = app.test_client().get("/no-such-page").text
html = make_static(missing_page, "")[0].replace("<head>", '<head>\n  <base href="/Hotel-Reservation/">', 1)
(output / "404.html").write_text(html, encoding="utf-8", newline="\n")
