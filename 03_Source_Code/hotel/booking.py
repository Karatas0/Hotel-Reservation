from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from . import db
from .auth import field, role_required

bp = Blueprint("booking", __name__)


def dates_are_valid(check_in, check_out):
    if check_in and check_out and date.today() <= check_in < check_out:
        return True
    flash("Check-in cannot be in the past and check-out must be after check-in.", "danger")
    return False


@bp.route("/search")
def search():
    check_in = request.args.get("check_in", type=date.fromisoformat)
    check_out = request.args.get("check_out", type=date.fromisoformat)
    people = request.args.get("people", 1, type=int)

    rooms = []
    nights = 0
    if request.args and dates_are_valid(check_in, check_out):
        nights = (check_out - check_in).days
        rooms = db.fetch_all(
            """SELECT r.room_id, r.room_number, rt.type_name, rt.capacity, rt.base_price
               FROM rooms r
               JOIN room_types rt ON rt.room_type_id = r.room_type_id
               WHERE rt.capacity >= %s
                 AND r.status <> 'MAINTENANCE'
                 AND NOT EXISTS (
                     SELECT 1 FROM bookings b
                     WHERE b.room_id = r.room_id
                       AND b.booking_status IN ('CONFIRMED', 'CHECKED_IN')
                       AND b.check_in_date < %s
                       AND b.check_out_date > %s
                 )
               ORDER BY rt.base_price, r.room_number""",
            (people, check_out, check_in),
        )

    if g.user is None:
        session["last_search"] = request.full_path

    guests = []
    if g.user and g.user["role"] == "STAFF":
        guests = db.fetch_all("SELECT user_id, full_name FROM users WHERE role = 'GUEST' ORDER BY full_name")
    return render_template(
        "search.html",
        rooms=rooms, nights=nights, guests=guests, check_in=check_in, check_out=check_out, people=people,
    )


@bp.route("/book", methods=["POST"])
@role_required("GUEST", "STAFF")
def book():
    room_id = request.form.get("room_id", type=int)
    check_in = request.form.get("check_in", type=date.fromisoformat)
    check_out = request.form.get("check_out", type=date.fromisoformat)
    if not dates_are_valid(check_in, check_out):
        return redirect(url_for("booking.search"))

    guest_id = g.user["user_id"]
    if g.user["role"] == "STAFF":
        guest_id = request.form.get("guest_id", type=int)

    with db.get_db() as connection, connection.cursor() as cursor:
        cursor.execute(
            """SELECT rt.base_price
               FROM rooms r
               JOIN room_types rt ON rt.room_type_id = r.room_type_id
               WHERE r.room_id = %s AND r.status <> 'MAINTENANCE'
               FOR UPDATE OF r""",
            (room_id,),
        )
        room = cursor.fetchone()
        if room is None:
            abort(404)

        cursor.execute(
            """SELECT booking_id FROM bookings
               WHERE room_id = %s
                 AND booking_status IN ('CONFIRMED', 'CHECKED_IN')
                 AND check_in_date < %s
                 AND check_out_date > %s""",
            (room_id, check_out, check_in),
        )
        if cursor.fetchone():
            flash("Somebody else has just booked this room. Please choose another one.", "danger")
            return redirect(url_for("booking.search"))

        cursor.execute(
            """INSERT INTO bookings (guest_id, room_id, check_in_date, check_out_date, total_room_price)
               VALUES (%s, %s, %s, %s, %s)
               RETURNING booking_id""",
            (guest_id, room_id, check_in, check_out, room["base_price"] * (check_out - check_in).days),
        )
        booking_id = cursor.fetchone()["booking_id"]

    flash("The room is booked.", "success")
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))


@bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@role_required("GUEST", "STAFF")
def cancel(booking_id):
    booking = db.fetch_one("SELECT guest_id, booking_status FROM bookings WHERE booking_id = %s", (booking_id,))
    if booking is None or booking["booking_status"] != "CONFIRMED":
        abort(404)
    if g.user["role"] == "GUEST" and booking["guest_id"] != g.user["user_id"]:
        abort(404)
    db.execute(
        "UPDATE bookings SET booking_status = 'CANCELLED' WHERE booking_id = %s AND booking_status = 'CONFIRMED'",
        (booking_id,),
        "The booking is cancelled.",
    )
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))


@bp.route("/bookings/<int:booking_id>/check-in", methods=["POST"])
@role_required("STAFF")
def check_in(booking_id):
    with db.get_db() as connection, connection.cursor() as cursor:
        cursor.execute(
            """SELECT b.room_id, r.status
               FROM bookings b
               JOIN rooms r ON r.room_id = b.room_id
               WHERE b.booking_id = %s AND b.booking_status = 'CONFIRMED' AND b.check_in_date <= CURRENT_DATE
               FOR UPDATE""",
            (booking_id,),
        )
        booking = cursor.fetchone()
        if booking is None:
            abort(404)
        if booking["status"] == "AVAILABLE":
            cursor.execute("UPDATE bookings SET booking_status = 'CHECKED_IN' WHERE booking_id = %s", (booking_id,))
            cursor.execute("UPDATE rooms SET status = 'OCCUPIED' WHERE room_id = %s", (booking["room_id"],))
            flash("The guest is checked in.", "success")
        else:
            flash("The room is not ready yet.", "danger")
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))


@bp.route("/bookings/<int:booking_id>/check-out", methods=["POST"])
@role_required("STAFF")
def check_out(booking_id):
    with db.get_db() as connection, connection.cursor() as cursor:
        cursor.execute(
            """SELECT room_id, total_room_price FROM bookings
               WHERE booking_id = %s AND booking_status = 'CHECKED_IN'
               FOR UPDATE""",
            (booking_id,),
        )
        booking = cursor.fetchone()
        if booking is None:
            abort(404)
        cursor.execute(
            """SELECT COALESCE(SUM(quantity * unit_price_at_booking), 0) AS total
               FROM booking_services WHERE booking_id = %s""",
            (booking_id,),
        )
        services = cursor.fetchone()
        cursor.execute(
            "INSERT INTO payments (booking_id, processed_by, amount, payment_method) VALUES (%s, %s, %s, %s)",
            (booking_id, g.user["user_id"], booking["total_room_price"] + services["total"], field("payment_method")),
        )
        cursor.execute("UPDATE bookings SET booking_status = 'CHECKED_OUT' WHERE booking_id = %s", (booking_id,))
        cursor.execute("UPDATE rooms SET status = 'CLEANING' WHERE room_id = %s", (booking["room_id"],))
    flash("The payment is saved and the guest is checked out.", "success")
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))
