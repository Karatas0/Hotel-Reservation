from datetime import date, datetime, timedelta

from flask import Blueprint, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from psycopg2.extras import Json

from . import db
from .auth import field, role_required

bp = Blueprint("booking", __name__)


def read_time(text):
    return datetime.strptime(text, "%H:%M").time()


def read_stay(values):
    first_day = values.get("check_in", type=date.fromisoformat)
    last_day = values.get("check_out", type=date.fromisoformat)
    arrival = values.get("check_in_time", type=read_time)
    if not first_day or not last_day or arrival is None:
        return None, None
    return datetime.combine(first_day, arrival), datetime.combine(last_day, arrival)


def search_error(check_in, check_out, people):
    if not check_in:
        return "Please choose the dates and the check-in time."
    if not date.today() <= check_in.date() < check_out.date():
        return "Check-in cannot be in the past and check-out must be after check-in."
    if check_in < datetime.now().replace(minute=0, second=0, microsecond=0):
        return "This check-in time has already passed. Please choose a later time."
    if check_out.date() > date.today() + timedelta(days=365):
        return "Rooms can be booked for the next 365 days only."
    if not 1 <= people <= 20:
        return "The number of guests must be between 1 and 20."
    return None


def search_link(check_in, check_out, people):
    return url_for(
        "booking.search",
        check_in=check_in.date(), check_in_time=f"{check_in:%H:%M}", check_out=check_out.date(), people=people,
    )


def usual_arrival():
    return max("14:00", f"{datetime.now():%H}:00")


@bp.route("/search")
def search():
    guests = []
    if g.user and g.user["role"] == "STAFF":
        guests = db.fetch_all("SELECT user_id, full_name, email FROM users WHERE role = 'GUEST' ORDER BY full_name")
    return render_template(
        "search.html",
        guests=guests,
        check_in_time=request.args.get("check_in_time", usual_arrival()),
        check_in=request.args.get("check_in", date.today(), type=date.fromisoformat),
        check_out=request.args.get("check_out", date.today() + timedelta(days=1), type=date.fromisoformat),
        people=request.args.get("people", 1, type=int),
    )


@bp.route("/api/rooms")
def api_rooms():
    check_in, check_out = read_stay(request.args)
    people = request.args.get("people", 1, type=int)
    error = search_error(check_in, check_out, people)
    if error:
        return jsonify(error=error), 400

    if g.user is None:
        session["last_search"] = search_link(check_in, check_out, people)

    rooms = db.fetch_all(
        """SELECT r.room_id, r.room_number, r.floor, rt.type_name, rt.capacity, rt.base_price,
                  rt.capacity >= %s
                  AND r.status <> 'MAINTENANCE'
                  AND NOT EXISTS (
                      SELECT 1 FROM bookings b
                      WHERE b.room_id = r.room_id
                        AND b.booking_status IN ('CONFIRMED', 'CHECKED_IN')
                        AND b.check_in_date + b.check_in_time < %s
                        AND (b.check_out_date + b.check_in_time > %s
                             OR (b.booking_status = 'CHECKED_IN'
                                 AND b.check_out_date + b.check_in_time < LOCALTIMESTAMP
                                 AND %s = CURRENT_DATE))
                  ) AS is_free
           FROM rooms r
           JOIN room_types rt ON rt.room_type_id = r.room_type_id
           ORDER BY r.room_number""",
        (people, check_out, check_in, check_in.date()),
    )
    return jsonify(days=(check_out - check_in).days, rooms=rooms)


@bp.route("/book", methods=["POST"])
@role_required("GUEST", "STAFF")
def book():
    room_id = request.form.get("room_id", type=int)
    check_in, check_out = read_stay(request.form)
    people = request.form.get("people", 1, type=int)
    error = search_error(check_in, check_out, people)
    if error:
        flash(error, "danger")
        return redirect(url_for("booking.search"))

    search_page = search_link(check_in, check_out, people)
    guest_id = g.user["user_id"]
    if g.user["role"] == "STAFF":
        guest_id = request.form.get("guest_id", type=int)
        if db.fetch_one("SELECT 1 FROM users WHERE user_id = %s AND role = 'GUEST'", (guest_id,)) is None:
            flash("Please choose the guest first.", "danger")
            return redirect(search_page)

    with db.get_db() as connection, connection.cursor() as cursor:
        cursor.execute(
            """SELECT rt.base_price
               FROM rooms r
               JOIN room_types rt ON rt.room_type_id = r.room_type_id
               WHERE r.room_id = %s AND r.status <> 'MAINTENANCE' AND rt.capacity >= %s
               FOR UPDATE OF r""",
            (room_id, people),
        )
        room = cursor.fetchone()
        if room is None:
            flash("This room is closed or too small. Please choose another one.", "danger")
            return redirect(search_page)

        cursor.execute(
            """SELECT booking_id FROM bookings
               WHERE room_id = %s
                 AND booking_status IN ('CONFIRMED', 'CHECKED_IN')
                 AND check_in_date + check_in_time < %s
                 AND (check_out_date + check_in_time > %s
                      OR (booking_status = 'CHECKED_IN'
                          AND check_out_date + check_in_time < LOCALTIMESTAMP
                          AND %s = CURRENT_DATE))""",
            (room_id, check_out, check_in, check_in.date()),
        )
        if cursor.fetchone():
            flash("Somebody else has just booked this room. Please choose another one.", "danger")
            return redirect(search_page)

        cursor.execute(
            """INSERT INTO bookings (guest_id, room_id, check_in_date, check_in_time, check_out_date,
                                     total_room_price, preferences)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               RETURNING booking_id""",
            (
                guest_id, room_id, check_in.date(), check_in.time(), check_out.date(),
                room["base_price"] * (check_out - check_in).days,
                Json({"pet": True} if request.form.get("pet") else {}),
            ),
        )
        booking_id = cursor.fetchone()["booking_id"]

    flash("The room is booked.", "success")
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))


@bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@role_required("GUEST", "STAFF")
def cancel(booking_id):
    booking = db.fetch_one("SELECT guest_id FROM bookings WHERE booking_id = %s", (booking_id,))
    if booking is None:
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
               WHERE b.booking_id = %s AND b.booking_status = 'CONFIRMED'
                 AND b.check_in_date <= CURRENT_DATE AND b.check_out_date > CURRENT_DATE
               FOR UPDATE""",
            (booking_id,),
        )
        booking = cursor.fetchone()
        if booking is None:
            flash("This booking cannot be checked in now.", "danger")
        elif booking["status"] == "AVAILABLE":
            cursor.execute("UPDATE bookings SET booking_status = 'CHECKED_IN' WHERE booking_id = %s", (booking_id,))
            cursor.execute("UPDATE rooms SET status = 'OCCUPIED' WHERE room_id = %s", (booking["room_id"],))
            flash("The guest is checked in.", "success")
        else:
            flash("The room is not ready yet.", "danger")
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))


@bp.route("/bookings/<int:booking_id>/check-out", methods=["POST"])
@role_required("STAFF")
def check_out(booking_id):
    db.execute(
        "CALL check_out_booking(%s, %s, %s)",
        (booking_id, g.user["user_id"], field("payment_method")),
        "The payment is saved and the guest is checked out.",
    )
    return redirect(url_for("staff.booking_detail", booking_id=booking_id))
