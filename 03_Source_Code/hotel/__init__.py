import os

import psycopg2
from flask import Flask, render_template

from . import admin, auth, booking, db, guest, staff


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

    app.teardown_appcontext(db.close_db)
    app.register_blueprint(auth.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(staff.bp)
    app.register_blueprint(guest.bp)
    app.register_blueprint(booking.bp)

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(405)
    @app.errorhandler(413)
    def page_error(error):
        return render_template("message.html", title=error.name, text=error.description), error.code

    @app.errorhandler(psycopg2.Error)
    def database_error(error):
        app.logger.error(error)
        return render_template("message.html", title="Database error", text="Please try again later."), 500

    return app
