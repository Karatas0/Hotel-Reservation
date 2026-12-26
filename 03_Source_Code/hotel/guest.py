from flask import Blueprint, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from . import db
from .auth import field, password_is_valid, role_required

bp = Blueprint("guest", __name__)


@bp.route("/my-bookings")
@role_required("GUEST")
def my_bookings():
    rows = db.fetch_all(
        """SELECT b.*, r.room_number, rt.type_name
           FROM bookings b
           JOIN rooms r ON r.room_id = b.room_id
           JOIN room_types rt ON rt.room_type_id = r.room_type_id
           WHERE b.guest_id = %s
           ORDER BY b.check_in_date DESC""",
        (g.user["user_id"],),
    )
    return render_template("bookings.html", rows=rows, title="My Bookings")


@bp.route("/profile")
@role_required("GUEST")
def profile():
    return render_template("profile.html")


@bp.route("/profile/update", methods=["POST"])
@role_required("GUEST")
def update_profile():
    db.execute(
        "UPDATE users SET full_name = %s, email = LOWER(%s), phone = %s WHERE user_id = %s",
        (field("full_name"), field("email"), field("phone"), g.user["user_id"]),
        "Your profile is updated.",
    )
    password = request.form.get("password", "")
    if password and password_is_valid(password):
        db.execute(
            "UPDATE users SET password_hash = %s WHERE user_id = %s",
            (generate_password_hash(password), g.user["user_id"]),
            "Your password is changed.",
        )
    return redirect(url_for("guest.profile"))
