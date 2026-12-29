import secrets
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from . import db
from .auth import field, is_valid, role_required

bp = Blueprint("staff", __name__)


@bp.route("/front-desk")
@role_required("STAFF")
def front_desk():
    arrivals = db.fetch_one(
        "SELECT COUNT(*) FROM bookings WHERE booking_status = 'CONFIRMED' "
        "AND check_in_date <= CURRENT_DATE AND check_out_date > CURRENT_DATE"
    )
    departures = db.fetch_one(
        "SELECT COUNT(*) FROM bookings WHERE booking_status = 'CHECKED_IN' AND check_out_date <= CURRENT_DATE"
    )
    available = db.fetch_one("SELECT COUNT(*) FROM rooms WHERE status = 'AVAILABLE'")
    cleaning = db.fetch_one("SELECT COUNT(*) FROM rooms WHERE status = 'CLEANING'")
    rows = db.fetch_all(
        """SELECT b.booking_id, b.booking_status, u.full_name, r.room_number,
                  CASE WHEN b.booking_status = 'CONFIRMED' THEN 'Arrival'
                       WHEN b.check_out_date < CURRENT_DATE THEN 'Overdue'
                       ELSE 'Departure' END AS type,
                  b.total_room_price + COALESCE(SUM(bs.quantity * bs.unit_price_at_booking), 0) AS total
           FROM bookings b
           JOIN users u ON u.user_id = b.guest_id
           JOIN rooms r ON r.room_id = b.room_id
           LEFT JOIN booking_services bs ON bs.booking_id = b.booking_id
           WHERE (b.booking_status = 'CONFIRMED' AND b.check_in_date <= CURRENT_DATE
                  AND b.check_out_date > CURRENT_DATE)
              OR (b.booking_status = 'CHECKED_IN' AND b.check_out_date <= CURRENT_DATE)
           GROUP BY b.booking_id, u.full_name, r.room_number
           ORDER BY b.booking_status DESC, r.room_number"""
    )
    return render_template(
        "front_desk.html",
        arrivals=arrivals["count"],
        departures=departures["count"],
        available=available["count"],
        cleaning=cleaning["count"],
        rows=rows,
    )


@bp.route("/bookings")
@role_required("STAFF", "ADMIN")
def bookings():
    rows = db.fetch_all(
        """SELECT b.*, u.full_name, r.room_number, rt.type_name
           FROM bookings b
           JOIN users u ON u.user_id = b.guest_id
           JOIN rooms r ON r.room_id = b.room_id
           JOIN room_types rt ON rt.room_type_id = r.room_type_id
           ORDER BY b.check_in_date DESC"""
    )
    return render_template("bookings.html", rows=rows, title="Bookings")


@bp.route("/bookings/<int:booking_id>")
@role_required("STAFF", "ADMIN", "GUEST")
def booking_detail(booking_id):
    booking = db.fetch_one(
        """SELECT b.*, u.full_name, r.room_number, rt.type_name
           FROM bookings b
           JOIN users u ON u.user_id = b.guest_id
           JOIN rooms r ON r.room_id = b.room_id
           JOIN room_types rt ON rt.room_type_id = r.room_type_id
           WHERE b.booking_id = %s""",
        (booking_id,),
    )
    if booking is None:
        abort(404)
    if g.user["role"] == "GUEST" and booking["guest_id"] != g.user["user_id"]:
        abort(404)

    items = db.fetch_all(
        """SELECT bs.*, s.service_name, bs.quantity * bs.unit_price_at_booking AS total
           FROM booking_services bs
           JOIN services s ON s.service_id = bs.service_id
           WHERE bs.booking_id = %s
           ORDER BY bs.booking_service_id""",
        (booking_id,),
    )
    payment = db.fetch_one("SELECT * FROM payments WHERE booking_id = %s", (booking_id,))
    services = db.fetch_all("SELECT * FROM services WHERE is_active ORDER BY service_name")

    total = booking["total_room_price"]
    for item in items:
        total = total + item["total"]

    can_edit = g.user["role"] == "STAFF" and booking["booking_status"] in ("CONFIRMED", "CHECKED_IN")
    return render_template(
        "booking_detail.html",
        booking=booking, items=items, payment=payment, services=services, total=total, can_edit=can_edit,
        today=date.today(),
    )


def check_booking_is_open(booking_id):
    booking = db.fetch_one("SELECT booking_status FROM bookings WHERE booking_id = %s", (booking_id,))
    if booking is None or booking["booking_status"] not in ("CONFIRMED", "CHECKED_IN"):
        abort(404)


@bp.route("/bookings/<int:booking_id>/services/add", methods=["POST"])
@role_required("STAFF")
def add_booking_service(booking_id):
    check_booking_is_open(booking_id)
    service = db.fetch_one(
        "SELECT service_id, unit_price FROM services WHERE service_id = %s AND is_active",
        (request.form.get("service_id", type=int),),
    )
    if service is None:
        abort(404)
    db.execute(
        """INSERT INTO booking_services (booking_id, service_id, quantity, unit_price_at_booking)
           VALUES (%s, %s, %s, %s)""",
        (booking_id, service["service_id"], field("quantity"), service["unit_price"]),
        "Service added to the booking.",
    )
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))


@bp.route("/bookings/<int:booking_id>/services/<int:item_id>/update", methods=["POST"])
@role_required("STAFF")
def update_booking_service(booking_id, item_id):
    check_booking_is_open(booking_id)
    db.execute(
        "UPDATE booking_services SET quantity = %s WHERE booking_service_id = %s AND booking_id = %s",
        (field("quantity"), item_id, booking_id),
        "Quantity updated.",
    )
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))


@bp.route("/bookings/<int:booking_id>/services/<int:item_id>/delete", methods=["POST"])
@role_required("STAFF")
def delete_booking_service(booking_id, item_id):
    check_booking_is_open(booking_id)
    db.execute(
        "DELETE FROM booking_services WHERE booking_service_id = %s AND booking_id = %s",
        (item_id, booking_id),
        "Service removed from the booking.",
    )
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))


@bp.route("/rooms")
@role_required("STAFF")
def rooms():
    rows = db.fetch_all(
        """SELECT r.*, rt.type_name
           FROM rooms r
           JOIN room_types rt ON rt.room_type_id = r.room_type_id
           ORDER BY r.room_number"""
    )
    return render_template("room_status.html", rows=rows)


@bp.route("/rooms/<int:room_id>/status", methods=["POST"])
@role_required("STAFF")
def update_room_status(room_id):
    room = db.fetch_one("SELECT status FROM rooms WHERE room_id = %s", (room_id,))
    if room is None:
        abort(404)
    if "OCCUPIED" in (room["status"], field("status")):
        flash("OCCUPIED is set at check-in and it only changes at check-out.", "danger")
        return redirect(url_for("staff.rooms"))
    db.execute(
        "UPDATE rooms SET status = %s WHERE room_id = %s AND status <> 'OCCUPIED'",
        (field("status"), room_id),
        "Room status updated.",
    )
    return redirect(url_for("staff.rooms"))


@bp.route("/guests")
@role_required("STAFF")
def guests():
    rows = db.fetch_all("SELECT full_name, email, phone FROM users WHERE role = 'GUEST' ORDER BY full_name")
    return render_template("guests.html", rows=rows, form=request.form)


@bp.route("/guests/add", methods=["POST"])
@role_required("STAFF")
def add_guest():
    random_password = secrets.token_hex(16)
    if is_valid("full_name", "email", "phone"):
        saved = db.execute(
            """INSERT INTO users (full_name, email, phone, password_hash, role)
               VALUES (%s, LOWER(%s), %s, %s, 'GUEST')""",
            (field("full_name"), field("email"), field("phone"), generate_password_hash(random_password)),
            "Guest added.",
        )
        if saved:
            return redirect(url_for("staff.guests"))
    return guests()
