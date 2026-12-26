import os
import statistics
import time
from pathlib import Path

import duckdb
import psycopg2
from dotenv import load_dotenv

FOLDER = Path(__file__).resolve().parent
DATA = FOLDER / "data"
TABLES = {
    "bookings": {
        "booking_id": "INTEGER",
        "room_id": "INTEGER",
        "check_in_date": "DATE",
        "check_out_date": "DATE",
        "total_room_price": "DECIMAL(10,2)",
        "booking_status": "VARCHAR",
    },
    "rooms": {"room_id": "INTEGER", "room_type_id": "INTEGER"},
    "room_types": {"room_type_id": "INTEGER", "type_name": "VARCHAR"},
}
REPEAT = 11


def export_tables(postgres, duck):
    DATA.mkdir(exist_ok=True)
    for table, columns in TABLES.items():
        csv_file = DATA / f"{table}.csv"
        parquet_file = DATA / f"{table}.parquet"
        with open(csv_file, "w", encoding="utf-8", newline="") as file:
            postgres.copy_expert(f"COPY (SELECT {', '.join(columns)} FROM {table}) TO STDOUT WITH CSV HEADER", file)
        duck.execute(
            f"""COPY (SELECT * FROM read_csv('{csv_file.as_posix()}', header = true, columns = {columns}))
                TO '{parquet_file.as_posix()}' (FORMAT parquet)"""
        )
        duck.execute(f"CREATE VIEW {table} AS SELECT * FROM '{parquet_file.as_posix()}'")
        csv_file.unlink()


def read_queries():
    parts = (FOLDER / "queries.sql").read_text(encoding="utf-8").split("-- name: ")[1:]
    return [part.split("\n", 1) for part in parts]


def run(cursor, sql):
    times = []
    for _ in range(REPEAT):
        start = time.perf_counter()
        cursor.execute(sql)
        rows = cursor.fetchall()
        times.append((time.perf_counter() - start) * 1000)
    return rows, statistics.median(times)


def main():
    load_dotenv(FOLDER.parent / "03_Source_Code" / ".env")
    connection = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname="hotel_test",
        user="hotel_readonly",
        password=os.environ["READONLY_PASSWORD"],
    )
    postgres = connection.cursor()
    duck = duckdb.connect()
    export_tables(postgres, duck)

    postgres.execute("SELECT COUNT(*) FROM bookings")
    print("Bookings:", postgres.fetchone()[0])

    for name, sql in read_queries():
        postgres_rows, postgres_time = run(postgres, sql)
        duck_rows, duck_time = run(duck, sql)
        same = sorted(map(str, postgres_rows)) == sorted(map(str, duck_rows))
        print()
        print(name)
        for row in duck_rows[:5]:
            print("  ", *row, sep="  ")
        print(f"  PostgreSQL {postgres_time:.1f} ms, DuckDB {duck_time:.1f} ms, same result: {same}")

    connection.close()


if __name__ == "__main__":
    main()
