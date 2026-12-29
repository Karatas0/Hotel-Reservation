import functools
import re
from datetime import date, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import db

bp = Blueprint("auth", __name__)


def field(name):
    return request.form.get(name, "").replace("\x00", "").strip() or None


def password_is_valid(password, password_again):
    if not 8 <= len(password) <= 64:
        flash("Password must have 8 to 64 characters.", "danger")
        return False
    if password != password_again:
        flash("The two passwords are not the same.", "danger")
        return False
    return True


def contact_is_valid():
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", field("email") or ""):
        flash("Please write a correct email, for example name@mail.com.", "danger")
        return False
    if field("phone") and not re.fullmatch(r"\+?([0-9] ?){10,15}", field("phone")):
        flash("Phone can only have numbers, for example 0541 220 10 01.", "danger")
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
                        OR (b.booking_status = 'CHECKED_IN' AND b.check_out_date < CURRENT_DATE))
             )
           GROUP BY rt.room_type_id
           ORDER BY rt.base_price"""
    )
    services = db.fetch_all("SELECT service_name, unit_price FROM services WHERE is_active ORDER BY service_name")
    today = date.today()
    return render_template(
        "home.html", room_types=room_types, services=services, today=today, tomorrow=today + timedelta(days=1)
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
    if contact_is_valid() and password_is_valid(password, request.form.get("password_again", "")):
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
