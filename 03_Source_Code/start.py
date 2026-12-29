import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser
from http.client import HTTPException
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
PYTHON = FOLDER / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
CLOUDFLARED = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
PSQL = ["docker", "compose", "exec", "-T", "db", "psql", "-U", "postgres", "-d", "hotel", "-v", "ON_ERROR_STOP=1", "-q"]


def run(*command):
    subprocess.run(command, cwd=FOLDER, check=True)


def is_free(port):
    with socket.socket() as connection:
        connection.settimeout(0.5)
        if connection.connect_ex(("127.0.0.1", port)) == 0:
            return False
    try:
        socket.create_server(("127.0.0.1", port)).close()
        return True
    except OSError:
        return False


def programs_on(port):
    if os.name == "nt":
        command = [
            "powershell", "-NoProfile", "-Command",
            f"Get-NetTCPConnection -State Listen -LocalPort {port} -ErrorAction SilentlyContinue | "
            "ForEach-Object { Get-CimInstance Win32_Process -Filter ('ProcessId=' + $_.OwningProcess) } | "
            "ForEach-Object { '' + $_.ProcessId + ' ' + $_.CommandLine }",
        ]
    else:
        list_programs = f"for p in $(lsof -ti tcp:{port} -sTCP:LISTEN); do echo $p $(ps -o command= -p $p); done"
        command = ["sh", "-c", list_programs]
    lines = subprocess.run(command, capture_output=True, text=True, errors="replace").stdout.splitlines()
    return [line.split(" ", 1) for line in lines if " " in line]


def close_old(port, name):
    if is_free(port):
        return True
    for number, command in programs_on(port):
        if name in command:
            os.kill(int(number), signal.SIGTERM)
    for _ in range(20):
        if is_free(port):
            return True
        time.sleep(0.25)
    return False


def choose_port():
    for port in range(5000, 5010):
        if is_free(port) or close_old(port, "--app hotel"):
            return port
        print(f"Port {port} is used by another program. Trying the next one.")
    sys.exit("Ports 5000 to 5009 are all in use. Close one of those programs and run this command again.")


def create_settings():
    if (FOLDER / ".env").exists():
        return
    lines = (FOLDER / ".env.example").read_text().splitlines()
    lines = [line.split("=")[0] + "=" + secrets.token_hex(16) if "change_me" in line else line for line in lines]
    (FOLDER / ".env").write_text("\n".join(lines) + "\n")


def choose_database_port():
    settings = (FOLDER / ".env").read_text()
    port = int(re.search(r"DB_PORT=(\d+)", settings)[1])
    while not is_free(port):
        port += 1
    (FOLDER / ".env").write_text(re.sub(r"DB_PORT=\d+", f"DB_PORT={port}", settings))


def start_database():
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        run("docker", "desktop", "start")
    running = subprocess.run(
        ["docker", "compose", "ps", "-q", "--status", "running", "db"], cwd=FOLDER, capture_output=True, text=True
    )
    if not running.stdout.strip():
        choose_database_port()
    run("docker", "compose", "up", "-d", "--wait")


def load_tables(reset):
    question = "SELECT constraint_name FROM information_schema.table_constraints WHERE table_name = 'users'"
    answer = subprocess.run(PSQL + ["-At", "-c", question], cwd=FOLDER, check=True, capture_output=True, text=True)
    rules = answer.stdout.split()
    if rules and "phone_with_country_code" not in rules and not reset:
        sys.exit(
            "The tables are from an older version. Run: python start.py --reset\n"
            "This deletes the bookings and accounts you added and loads the sample data again."
        )
    if reset or not rules:
        run(
            *PSQL, "-f", "/sql/schema.sql", "-f", "/sql/seed.sql",
            "-f", "/sql/views_procedures_triggers.sql", "-f", "/sql/demo_data.sql",
        )
    run(*PSQL, "-f", "/sql/indexes_and_rbac.sql")


def install_packages():
    if not PYTHON.exists():
        venv.create(FOLDER / ".venv", with_pip=True)
    run(PYTHON, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", "requirements.txt")


def find_cloudflared():
    return shutil.which("cloudflared", path=str(FOLDER) + os.pathsep + os.environ["PATH"])


def download_cloudflared():
    if os.name != "nt":
        return None
    print("Downloading cloudflared.exe from Cloudflare. This is done only once.")
    program = FOLDER / "cloudflared.exe"
    try:
        program.write_bytes(urllib.request.urlopen(CLOUDFLARED, timeout=30).read())
    except (OSError, HTTPException):
        print("cloudflared.exe could not be downloaded.")
        return None
    return str(program)


def is_reachable(address):
    try:
        return urllib.request.urlopen(address, timeout=10).status == 200
    except OSError:
        return False


def tunnel_ports(port):
    return [port + 20000, port + 20010, port + 20020]


def tunnel_address(tunnel_port):
    status = f"http://127.0.0.1:{tunnel_port}"
    try:
        urllib.request.urlopen(status + "/ready", timeout=3)
        return "https://" + json.load(urllib.request.urlopen(status + "/quicktunnel", timeout=3))["hostname"]
    except OSError:
        return None


def start_tunnel(port, tunnel_port, program):
    close_old(tunnel_port, "cloudflared")
    subprocess.Popen(
        [
            program, "tunnel", "--no-autoupdate", "--metrics", f"127.0.0.1:{tunnel_port}",
            "--url", f"http://127.0.0.1:{port}",
        ],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), start_new_session=True,
    )


def find_addresses(port):
    addresses = {tunnel_port: tunnel_address(tunnel_port) for tunnel_port in tunnel_ports(port)}
    return {tunnel_port: address for tunnel_port, address in addresses.items() if address}


def close_tunnels(port):
    for tunnel_port in tunnel_ports(port):
        close_old(tunnel_port, "cloudflared")


def announce(port, program):
    addresses = find_addresses(port)
    if not any(is_reachable(address) for address in addresses.values()):
        for tunnel_port in tunnel_ports(port):
            if tunnel_port not in addresses:
                start_tunnel(port, tunnel_port, program)
        for _ in range(15):
            addresses = find_addresses(port)
            if len(addresses) == 3:
                break
            time.sleep(1)
    if not addresses:
        print("Cloudflare did not give a public address. The website opens only on this computer.")
        return
    print("\nWaiting for Cloudflare. The first address that works opens in the browser. The others stay open too:")
    for address in addresses.values():
        print("  " + address)
    while True:
        for address in addresses.values():
            if is_reachable(address):
                print("\n" + "=" * 70)
                print(f"  THIS COMPUTER:  http://127.0.0.1:{port}")
                print("  PUBLIC ADDRESS: " + address)
                print("=" * 70 + "\n")
                webbrowser.open(address)
                return
        time.sleep(5)


def main():
    port = choose_port()
    print("1/4 Settings")
    create_settings()
    print("2/4 Database")
    start_database()
    load_tables(reset="--reset" in sys.argv)
    print("3/4 Python packages")
    install_packages()
    print(f"4/4 Website: http://127.0.0.1:{port}")
    print("Accounts: admin@hotel.com, omer@hotel.com (staff), yasin@hotel.com (guest). Password: 12345678")
    program = None if "--local" in sys.argv else find_cloudflared() or download_cloudflared()
    if program:
        threading.Thread(target=announce, args=[port, program], daemon=True).start()
    else:
        close_tunnels(port)
        print("There is no public address. The website opens only on this computer.")
    threading.Timer(2, webbrowser.open, [f"http://127.0.0.1:{port}"]).start()
    try:
        subprocess.run([PYTHON, "-m", "flask", "--app", "hotel", "run", "--port", str(port)], cwd=FOLDER)
        print("The website in this window is closed.")
    except KeyboardInterrupt:
        close_tunnels(port)
        raise


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError:
        sys.exit("Docker is not installed. Install Docker Desktop and run this command again.")
    except subprocess.CalledProcessError:
        sys.exit("This step failed. The reason is written above.")
    except KeyboardInterrupt:
        print("The website is closed.")
