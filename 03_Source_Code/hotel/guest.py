from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .auth import field, is_valid, password_is_valid, role_required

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
           ORDER BY b.check_in_date DESC, b.check_in_time DESC""",
        (g.user["user_id"],),
    )
    return render_template("bookings.html", rows=rows, title="My Bookings")


@bp.route("/profile")
@role_required("GUEST")
def profile():
    return render_template("profile.html", form=request.form or g.user)


@bp.route("/profile/update", methods=["POST"])
@role_required("GUEST")
def update_profile():
    if is_valid("full_name", "email", "phone"):
        saved = db.execute(
            "UPDATE users SET full_name = %s, email = LOWER(%s), phone = %s WHERE user_id = %s",
            (field("full_name"), field("email"), field("phone"), g.user["user_id"]),
            "Your profile is updated.",
        )
        if saved:
            return redirect(url_for("guest.profile"))
    return profile()


@bp.route("/profile/password", methods=["POST"])
@role_required("GUEST")
def change_password():
    user = db.fetch_one("SELECT password_hash FROM users WHERE user_id = %s", (g.user["user_id"],))
    new_password = request.form.get("new_password", "")
    if not check_password_hash(user["password_hash"], request.form.get("current_password", "")):
        flash("Your old password is wrong.", "danger")
    elif password_is_valid(new_password, request.form.get("new_password_again", "")):
        db.execute(
            "UPDATE users SET password_hash = %s WHERE user_id = %s",
            (generate_password_hash(new_password), g.user["user_id"]),
            "Your password is changed.",
        )
    return redirect(url_for("guest.profile"))
