"""Sao lưu và kiểm tra dữ liệu Docker trên máy dev.

Mở Terminal trong VS Code tại thư mục chứa docker-compose.yml.
Chọn một lệnh dưới đây rồi dán vào Terminal và nhấn Enter.

1. Tạo bản sao (tạm dừng rồi bật lại backend và ba database)
   python scripts/backup.py backup

2. Khôi phục thử bản sao mới nhất vào volume tạm, giữ nguyên dữ liệu gốc
   python scripts/backup.py verify
"""
import argparse
from datetime import datetime
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
SERVICES = ("mysql", "mongo", "redis")
MOUNTS = {"mysql": "/var/lib/mysql", "mongo": "/data/db", "redis": "/data"}
BASE = Path.home() / "auth-backups"
COMPOSE = ["docker", "compose", "-f", "docker-compose.yml"]
COUNT = ["mysql", "sh", "-c", 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u auth auth -N -e "SELECT COUNT(*) FROM users"']


def run(*args, capture=False):
    result = subprocess.run(args, cwd=ROOT, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else None


def archive(compose, folder, service, extract=False):
    cid = run(*compose, "ps", "-aq", service, capture=True)
    if len(cid.split()) != 1:
        raise ValueError(f"Expected one container for {service}")
    state = run("docker", "inspect", "-f", "{{.State.Status}}:{{.State.ExitCode}}",
                cid, capture=True)
    expected = "created:0" if extract else "exited:0"
    if state != expected:
        raise ValueError(f"{service}: expected {expected}, got {state}")
    target = MOUNTS[service]
    volume = run("docker", "inspect", "-f",
                 '{{range .Mounts}}{{if eq .Destination "' + target + '"}}{{.Name}}{{end}}{{end}}',
                 cid, capture=True)
    if not volume or (extract and volume != f"{compose[-1]}_{service}_data"):
        raise ValueError(f"Unexpected volume for {service}")
    mode = "ro" if extract else "rw"
    run("docker", "run", "--rm", "--network", "none",
        "-v", f"{volume}:/db:" + ("rw" if extract else "ro"),
        "-v", f"{folder}:/backup:{mode}", "redis:7.4-alpine",
        "tar", "-xzf" if extract else "-czf", f"/backup/{service}.tgz", "-C", "/db",
        *([] if extract else ["."]))


def backup():
    running = run(*COMPOSE, "ps", "--services", "--status", "running", capture=True)
    if not set((*SERVICES, "backend")).issubset(running.split()):
        raise ValueError("Start the application first: docker compose up -d --wait")
    folder = BASE / datetime.now().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, mode=0o700)
    (folder / "images.txt").write_text(run(*COMPOSE, "images", capture=True), encoding="utf8")
    try:
        run(*COMPOSE, "stop", "-t", "90", "backend", "sync")
        count = run(*COMPOSE, "exec", "-T", *COUNT, capture=True)
        run(*COMPOSE, "stop", "-t", "90", *SERVICES)
        for service in SERVICES:
            archive(COMPOSE, folder, service)
        (folder / "users.txt").write_text(str(int(count)), encoding="ascii")
    finally:
        run(*COMPOSE, "start", "--wait", *SERVICES, "backend")
        if "sync" in running.split():
            run(*COMPOSE, "start", "sync")
    print("Backup OK:", folder)


def verify(folder):
    if folder is None:
        completed = sorted(BASE.glob("*/users.txt"))
        if not completed:
            raise ValueError("No backup found. Run: python scripts/backup.py backup")
        folder = completed[-1].parent
    folder = folder.resolve()
    for name in ["users.txt", *(f"{s}.tgz" for s in SERVICES)]:
        if not (folder / name).is_file():
            raise ValueError(f"Missing file: {folder / name}")
    expected = int((folder / "users.txt").read_text(encoding="ascii"))
    trial = [*COMPOSE, "-p", "restore" + uuid4().hex]
    print("Checking:", folder, flush=True)
    try:
        run(*trial, "create", *SERVICES)
        for service in SERVICES:
            archive(trial, folder, service, extract=True)
        run(*trial, "up", "-d", "--wait", "--wait-timeout", "180", *SERVICES)
        actual = int(run(*trial, "exec", "-T", *COUNT, capture=True))
        if actual != expected:
            raise ValueError(f"User count mismatch: expected {expected}, got {actual}")
        run(*trial, "exec", "-T", "redis", "redis-cli", "DBSIZE")
    finally:
        # Only remove the volumes of this randomly named verification project.
        run(*trial, "down", "--volumes")
    print(f"Restore check OK: {actual} users")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("action", choices=["backup", "verify"])
    parser.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "backup" and args.folder:
        parser.error("Only verify accepts a folder")
    try:
        if args.action == "backup":
            backup()
        else:
            verify(args.folder)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Error: {error}")
