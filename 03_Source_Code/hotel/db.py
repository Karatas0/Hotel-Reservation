import os

import psycopg2
from flask import flash, g
from psycopg2 import errors
from psycopg2.extras import RealDictCursor


def get_db():
    if "db" not in g:
        g.db = psycopg2.connect(
            host=os.environ["DB_HOST"],
            port=os.environ["DB_PORT"],
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            cursor_factory=RealDictCursor,
        )
    return g.db


def close_db(error=None):
    if "db" in g:
        g.db.close()


def fetch_all(sql, params=()):
    with get_db() as connection, connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def fetch_one(sql, params=()):
    with get_db() as connection, connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()


def execute(sql, params, message):
    try:
        with get_db() as connection, connection.cursor() as cursor:
            cursor.execute(sql, params)
            if cursor.rowcount == 0:
                flash("Nothing is saved. The record does not exist or it has already changed.", "danger")
                return False
        flash(message, "success")
        return True
    except errors.UniqueViolation:
        flash("This record already exists.", "danger")
    except errors.ForeignKeyViolation:
        flash("This record is used by other records, so it cannot be deleted.", "danger")
    except errors.CheckViolation:
        flash("One of the values is not allowed, for example a negative price.", "danger")
    except errors.RaiseException as error:
        flash(error.diag.message_primary, "danger")
    except errors.NotNullViolation:
        flash("Please fill in all required fields.", "danger")
    except psycopg2.DataError:
        flash("One of the values has a wrong format or is too long.", "danger")
    return False
