import functools
import re
from datetime import date, datetime, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .countries import COUNTRIES

bp = Blueprint("auth", __name__)

RULES = {
    "full_name": (r"[A-Za-zÀ-ž]+([ .'\-]+[A-Za-zÀ-ž]+)+", "Please write the name and surname, only with letters."),
    "email": (r"[A-Za-z0-9._+\-]+@([A-Za-z0-9\-]+\.)+[A-Za-z]{2,}", "Please write a correct email, for example name@mail.com."),
    "phone": (
        r"\+90 5[0-9]{2} [0-9]{3} [0-9]{2} [0-9]{2}|\+(?!90 )[1-9][0-9]{0,3} [0-9]{6,12}",
        "Please choose your country and write your phone number. A number in Türkiye is like 5xx xxx xx xx.",
    ),
    "password": (
        r"(?=.*[A-ZÇĞİÖŞÜ])(?=.*[a-zçğıöşü])(?=.*[0-9])(?=.*[^A-Za-zÀ-ž0-9\s])\S{8,64}",
        "Password must have 8 to 64 characters with a capital letter, a small letter, a number and a special character. "
        "Spaces are not allowed.",
    ),
    "type_name": (r"[A-Za-zÀ-ž][A-Za-zÀ-ž0-9 \(\).,&\-]+", "The type name must start with a letter."),
    "service_name": (r"[A-Za-zÀ-ž][A-Za-zÀ-ž0-9 \(\).,&\-]+", "The service name must start with a letter."),
    "room_number": (r"[0-9]{3,4}", "Room number must have 3 or 4 digits, for example 101."),
}


def field(name):
    text = request.form.get(name, "").replace("\x00", "").strip()
    if name == "phone":
        code = request.form.get("country_code")
        text = f"{code} {text}" if code in COUNTRIES else ""
    return text or None


def is_valid(*names):
    for name in names:
        pattern, message = RULES[name]
        if not re.fullmatch(pattern, field(name) or ""):
            flash(message, "danger")
            return False
    return True


def password_is_valid(password, password_again):
    pattern, message = RULES["password"]
    if not re.fullmatch(pattern, password):
        flash(message, "danger")
        return False
    if password != password_again:
        flash("The two passwords are not the same.", "danger")
        return False
    return True


def role_required(*roles):
    def decorator(page):
        @functools.wraps(page)
        def check_role(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.login"))
            if g.user["role"] not in roles:
                abort(403)
            return page(*args, **kwargs)
        return check_role
    return decorator


@bp.app_context_processor
def add_rules():
    return {"rules": RULES, "countries": COUNTRIES}


@bp.before_app_request
def load_user():
    g.user = None
    if "user_id" in session:
        g.user = db.fetch_one(
            "SELECT user_id, full_name, email, phone, role FROM users WHERE user_id = %s",
            (session["user_id"],),
        )


def home():
    room_types = db.fetch_all(
        """SELECT rt.type_name, rt.description, rt.capacity, rt.base_price, COUNT(*) AS free_rooms
           FROM rooms r
           JOIN room_types rt ON rt.room_type_id = r.room_type_id
           WHERE r.status <> 'MAINTENANCE'
             AND NOT EXISTS (
                 SELECT 1 FROM bookings b
                 WHERE b.room_id = r.room_id
                   AND b.booking_status IN ('CONFIRMED', 'CHECKED_IN')
                   AND b.check_in_date <= CURRENT_DATE
                   AND (b.check_out_date > CURRENT_DATE
                        OR (b.booking_status = 'CHECKED_IN'
                            AND b.check_out_date + b.check_in_time < LOCALTIMESTAMP))
             )
           GROUP BY rt.room_type_id
           ORDER BY rt.base_price"""
    )
    services = db.fetch_all("SELECT service_name, unit_price FROM services WHERE is_active ORDER BY service_name")
    today = date.today()
    return render_template(
        "home.html", room_types=room_types, services=services, today=today, tomorrow=today + timedelta(days=1),
        arrival=max("14:00", f"{datetime.now():%H}:00"),
    )


@bp.route("/")
def index():
    if g.user is None:
        return home()
    if g.user["role"] == "ADMIN":
        return redirect(url_for("admin.rooms"))
    if g.user["role"] == "STAFF":
        return redirect(url_for("staff.front_desk"))
    return redirect(url_for("guest.my_bookings"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = db.fetch_one(
            "SELECT user_id, password_hash FROM users WHERE email = LOWER(%s)",
            (field("email"),),
        )
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session["user_id"] = user["user_id"]
            return redirect(session.pop("last_search", None) or url_for("auth.index"))
        flash("Email or password is wrong.", "danger")
    return render_template("login.html", form={}, login_email=field("email"))


@bp.route("/register", methods=["POST"])
def register():
    password = request.form.get("password", "")
    if is_valid("full_name", "email", "phone") and password_is_valid(password, request.form.get("password_again", "")):
        saved = db.execute(
            """INSERT INTO users (full_name, email, phone, password_hash, role)
               VALUES (%s, LOWER(%s), %s, %s, 'GUEST')""",
            (field("full_name"), field("email"), field("phone"), generate_password_hash(password)),
            "Your account is ready. You can log in now.",
        )
        if saved:
            return redirect(url_for("auth.login"))
    return render_template("login.html", form=request.form)


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.index"))
