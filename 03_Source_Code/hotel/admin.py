from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from . import db
from .auth import field, is_valid, password_is_valid, role_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/room-types")
@role_required("ADMIN")
def room_types(room_type_id=None):
    rows = db.fetch_all("SELECT * FROM room_types ORDER BY room_type_id DESC")
    edit = db.fetch_one(
        "SELECT * FROM room_types WHERE room_type_id = %s", (room_type_id or request.args.get("edit", type=int),)
    )
    return render_template("room_types.html", rows=rows, edit=edit, form=request.form or edit)


@bp.route("/room-types/add", methods=["POST"])
@role_required("ADMIN")
def add_room_type():
    if is_valid("type_name"):
        saved = db.execute(
            "INSERT INTO room_types (type_name, base_price, capacity, description) VALUES (%s, %s, %s, %s)",
            (field("type_name"), field("base_price"), field("capacity"), field("description")),
            "Room type added.",
        )
        if saved:
            return redirect(url_for("admin.room_types"))
    return room_types()


@bp.route("/room-types/<int:room_type_id>/update", methods=["POST"])
@role_required("ADMIN")
def update_room_type(room_type_id):
    if is_valid("type_name"):
        saved = db.execute(
            """UPDATE room_types SET type_name = %s, base_price = %s, capacity = %s, description = %s
               WHERE room_type_id = %s""",
            (field("type_name"), field("base_price"), field("capacity"), field("description"), room_type_id),
            "Room type updated.",
        )
        if saved:
            return redirect(url_for("admin.room_types"))
    return room_types(room_type_id)


@bp.route("/room-types/<int:room_type_id>/delete", methods=["POST"])
@role_required("ADMIN")
def delete_room_type(room_type_id):
    db.execute("DELETE FROM room_types WHERE room_type_id = %s", (room_type_id,), "Room type deleted.")
    return redirect(url_for("admin.room_types"))


@bp.route("/rooms")
@role_required("ADMIN")
def rooms(room_id=None):
    rows = db.fetch_all(
        """SELECT r.*, rt.type_name
           FROM rooms r
           JOIN room_types rt ON rt.room_type_id = r.room_type_id
           ORDER BY r.room_number"""
    )
    types = db.fetch_all("SELECT room_type_id, type_name FROM room_types ORDER BY type_name")
    edit = db.fetch_one("SELECT * FROM rooms WHERE room_id = %s", (room_id or request.args.get("edit", type=int),))
    return render_template("rooms.html", rows=rows, types=types, edit=edit, form=request.form or edit)


@bp.route("/rooms/add", methods=["POST"])
@role_required("ADMIN")
def add_room():
    if field("status") == "OCCUPIED":
        flash("OCCUPIED is set at check-in and it only changes at check-out.", "danger")
        return rooms()
    if is_valid("room_number"):
        saved = db.execute(
            "INSERT INTO rooms (room_number, floor, room_type_id, status) VALUES (%s, %s, %s, %s)",
            (field("room_number"), field("floor"), field("room_type_id"), field("status")),
            "Room added.",
        )
        if saved:
            return redirect(url_for("admin.rooms"))
    return rooms()


@bp.route("/rooms/<int:room_id>/update", methods=["POST"])
@role_required("ADMIN")
def update_room(room_id):
    room = db.fetch_one("SELECT status FROM rooms WHERE room_id = %s", (room_id,))
    if room and (room["status"] == "OCCUPIED") != (field("status") == "OCCUPIED"):
        flash("OCCUPIED is set at check-in and it only changes at check-out.", "danger")
        return rooms(room_id)
    if is_valid("room_number"):
        saved = db.execute(
            "UPDATE rooms SET room_number = %s, floor = %s, room_type_id = %s, status = %s WHERE room_id = %s",
            (field("room_number"), field("floor"), field("room_type_id"), field("status"), room_id),
            "Room updated.",
        )
        if saved:
            return redirect(url_for("admin.rooms"))
    return rooms(room_id)


@bp.route("/rooms/<int:room_id>/delete", methods=["POST"])
@role_required("ADMIN")
def delete_room(room_id):
    db.execute("DELETE FROM rooms WHERE room_id = %s", (room_id,), "Room deleted.")
    return redirect(url_for("admin.rooms"))


@bp.route("/services")
@role_required("ADMIN")
def services(service_id=None):
    rows = db.fetch_all("SELECT * FROM services ORDER BY service_id DESC")
    edit = db.fetch_one("SELECT * FROM services WHERE service_id = %s", (service_id or request.args.get("edit", type=int),))
    return render_template("services.html", rows=rows, edit=edit, form=request.form or edit)


@bp.route("/services/add", methods=["POST"])
@role_required("ADMIN")
def add_service():
    if is_valid("service_name"):
        saved = db.execute(
            "INSERT INTO services (service_name, unit_price, is_active) VALUES (%s, %s, %s)",
            (field("service_name"), field("unit_price"), field("is_active")),
            "Service added.",
        )
        if saved:
            return redirect(url_for("admin.services"))
    return services()


@bp.route("/services/<int:service_id>/update", methods=["POST"])
@role_required("ADMIN")
def update_service(service_id):
    if is_valid("service_name"):
        saved = db.execute(
            "UPDATE services SET service_name = %s, unit_price = %s, is_active = %s WHERE service_id = %s",
            (field("service_name"), field("unit_price"), field("is_active"), service_id),
            "Service updated.",
        )
        if saved:
            return redirect(url_for("admin.services"))
    return services(service_id)


@bp.route("/services/<int:service_id>/delete", methods=["POST"])
@role_required("ADMIN")
def delete_service(service_id):
    db.execute("DELETE FROM services WHERE service_id = %s", (service_id,), "Service deleted.")
    return redirect(url_for("admin.services"))


@bp.route("/staff")
@role_required("ADMIN")
def staff_accounts(user_id=None):
    rows = db.fetch_all(
        "SELECT user_id, full_name, email, phone FROM users WHERE role = 'STAFF' ORDER BY user_id DESC"
    )
    edit = db.fetch_one(
        "SELECT user_id, full_name, email, phone FROM users WHERE user_id = %s AND role = 'STAFF'",
        (user_id or request.args.get("edit", type=int),),
    )
    return render_template("staff_accounts.html", rows=rows, edit=edit, form=request.form or edit)


@bp.route("/staff/add", methods=["POST"])
@role_required("ADMIN")
def add_staff():
    password = request.form.get("password", "")
    if is_valid("full_name", "email", "phone") and password_is_valid(password, request.form.get("password_again", "")):
        saved = db.execute(
            """INSERT INTO users (full_name, email, phone, password_hash, role)
               VALUES (%s, LOWER(%s), %s, %s, 'STAFF')""",
            (field("full_name"), field("email"), field("phone"), generate_password_hash(password)),
            "Staff account added.",
        )
        if saved:
            return redirect(url_for("admin.staff_accounts"))
    return staff_accounts()


@bp.route("/staff/<int:user_id>/update", methods=["POST"])
@role_required("ADMIN")
def update_staff(user_id):
    if is_valid("full_name", "email", "phone"):
        saved = db.execute(
            "UPDATE users SET full_name = %s, email = LOWER(%s), phone = %s WHERE user_id = %s AND role = 'STAFF'",
            (field("full_name"), field("email"), field("phone"), user_id),
            "Staff account updated.",
        )
        if saved:
            return redirect(url_for("admin.staff_accounts"))
    return staff_accounts(user_id)


@bp.route("/staff/<int:user_id>/delete", methods=["POST"])
@role_required("ADMIN")
def delete_staff(user_id):
    db.execute("DELETE FROM users WHERE user_id = %s AND role = 'STAFF'", (user_id,), "Staff account deleted.")
    return redirect(url_for("admin.staff_accounts"))


def first_day_of_month(value):
    return date.fromisoformat(value + "-01")


@bp.route("/reports")
@role_required("ADMIN")
def reports():
    month = request.args.get("month", date.today().replace(day=1), type=first_day_of_month)
    room_types = db.fetch_all(
        """SELECT rt.type_name,
                  COUNT(*) AS bookings,
                  SUM(b.check_out_date - b.check_in_date) AS nights,
                  SUM(b.total_room_price) AS revenue
           FROM bookings b
           JOIN rooms r ON r.room_id = b.room_id
           JOIN room_types rt ON rt.room_type_id = r.room_type_id
           WHERE b.booking_status <> 'CANCELLED'
             AND b.check_in_date >= %s AND b.check_in_date < %s + INTERVAL '1 month'
           GROUP BY rt.type_name
           ORDER BY revenue DESC""",
        (month, month),
    )
    services = db.fetch_all(
        """SELECT s.service_name,
                  SUM(bs.quantity) AS quantity,
                  SUM(bs.quantity * bs.unit_price_at_booking) AS revenue
           FROM booking_services bs
           JOIN services s ON s.service_id = bs.service_id
           JOIN bookings b ON b.booking_id = bs.booking_id
           WHERE b.booking_status <> 'CANCELLED'
           GROUP BY s.service_name
           ORDER BY quantity DESC, revenue DESC
           LIMIT 10"""
    )
    return render_template(
        "reports.html", month=month.strftime("%Y-%m"), room_types=room_types, services=services
    )
