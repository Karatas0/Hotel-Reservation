import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
PYTHON = FOLDER / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
SITE = "http://127.0.0.1:5000"
PSQL = ["docker", "compose", "exec", "-T", "db", "psql", "-U", "postgres", "-d", "hotel", "-v", "ON_ERROR_STOP=1", "-q"]


def run(*command):
    subprocess.run(command, cwd=FOLDER, check=True)


def create_settings():
    if (FOLDER / ".env").exists():
        return
    lines = (FOLDER / ".env.example").read_text().splitlines()
    lines = [line.split("=")[0] + "=" + secrets.token_hex(16) if "change_me" in line else line for line in lines]
    (FOLDER / ".env").write_text("\n".join(lines) + "\n")


def start_database():
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        run("docker", "desktop", "start")
    run("docker", "compose", "up", "-d", "--wait")


def load_tables(reset):
    answer = subprocess.run(
        PSQL + ["-At", "-c", "SELECT to_regclass('bookings')"], cwd=FOLDER, check=True, capture_output=True, text=True
    )
    if reset or not answer.stdout.strip():
        run(
            *PSQL, "-f", "/sql/schema.sql", "-f", "/sql/seed.sql",
            "-f", "/sql/views_procedures_triggers.sql", "-f", "/sql/demo_data.sql",
        )
    run(*PSQL, "-f", "/sql/indexes_and_rbac.sql")


def install_packages():
    if not PYTHON.exists():
        venv.create(FOLDER / ".venv", with_pip=True)
    run(PYTHON, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", "requirements.txt")


def site_is_open():
    with socket.socket() as connection:
        return connection.connect_ex(("127.0.0.1", 5000)) == 0


def find_cloudflared():
    program = shutil.which("cloudflared", path=str(FOLDER) + os.pathsep + os.environ["PATH"])
    if program is None:
        sys.exit("cloudflared is not found. Put cloudflared.exe next to start.py and run this command again.")
    return program


def is_reachable(address):
    try:
        return urllib.request.urlopen(address, timeout=10).status == 200
    except OSError:
        return False


def announce(address):
    print("Cloudflare is preparing the public address. This can take 10 minutes. Do not close this window.")
    while not is_reachable(address):
        time.sleep(10)
    print("\n" + "=" * 70 + "\n  PUBLIC ADDRESS: " + address + "\n" + "=" * 70 + "\n")
    webbrowser.open(address)


def read_tunnel_log(tunnel):
    for line in tunnel.stderr:
        found = re.search(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com", line)
        if found:
            threading.Thread(target=announce, args=[found[0]], daemon=True).start()
        if " ERR " in line:
            print(line.strip())


def open_tunnel(program):
    tunnel = subprocess.Popen(
        [program, "tunnel", "--no-autoupdate", "--url", SITE], stderr=subprocess.PIPE, text=True, encoding="utf-8"
    )
    threading.Thread(target=read_tunnel_log, args=[tunnel], daemon=True).start()
    return tunnel


def run_website():
    run(PYTHON, "-m", "flask", "--app", "hotel", "run")


def share_website(program):
    tunnel = open_tunnel(program)
    try:
        if site_is_open():
            tunnel.wait()
        else:
            run_website()
    finally:
        tunnel.terminate()


def main():
    cloudflared = find_cloudflared() if "--share" in sys.argv else None
    print("1/4 Settings")
    create_settings()
    print("2/4 Database")
    start_database()
    load_tables(reset="--reset" in sys.argv)
    print("3/4 Python packages")
    install_packages()
    print("4/4 Website:", SITE)
    print("Accounts: admin@hotel.com, omer@hotel.com (staff), yasin@hotel.com (guest). Password: 12345678")
    if cloudflared:
        share_website(cloudflared)
    elif site_is_open():
        webbrowser.open(SITE)
    else:
        threading.Timer(2, webbrowser.open, [SITE]).start()
        run_website()


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError:
        sys.exit("Docker is not installed. Install Docker Desktop and run this command again.")
    except subprocess.CalledProcessError:
        sys.exit("This step failed. The reason is written above.")
    except KeyboardInterrupt:
        print("The website is closed.")
