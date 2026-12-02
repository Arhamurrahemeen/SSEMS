"""Create a timestamped MySQL backup of ssems_db using mysqldump."""

from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.config import settings  # noqa: E402


def find_mysqldump() -> str:
    exe = shutil.which("mysqldump")
    if exe:
        return exe
    candidate = Path(r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe")
    if candidate.exists():
        return str(candidate)
    raise FileNotFoundError("mysqldump executable not found in PATH or MySQL Server 8.0 bin directory")


def create_backup(output_dir: Path | None = None) -> Path:
    backup_dir = output_dir or (ROOT_DIR / "backups")
    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = backup_dir / f"{settings.DB_NAME}_backup_{timestamp}.sql"

    mysqldump_exe = find_mysqldump()
    env = os.environ.copy()
    env["MYSQL_PWD"] = settings.DB_PASSWORD

    cmd = [
        mysqldump_exe,
        f"--host={settings.DB_HOST}",
        f"--port={settings.DB_PORT}",
        f"--user={settings.DB_USER}",
        "--single-transaction",
        "--routines",
        "--triggers",
        "--events",
        settings.DB_NAME,
    ]

    with open(backup_file, "w", encoding="utf-8") as out:
        result = subprocess.run(
            cmd,
            stdout=out,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
            check=False,
        )

    if result.returncode != 0:
        if backup_file.exists():
            backup_file.unlink()
        raise RuntimeError(f"mysqldump failed (exit {result.returncode}): {result.stderr.strip()}")

    size = backup_file.stat().st_size
    if size < 500:
        raise RuntimeError(f"Backup file looks unexpectedly small ({size} bytes): {backup_file}")

    return backup_file


if __name__ == "__main__":
    path = create_backup()
    print(f"Backup created successfully: {path} ({path.stat().st_size:,} bytes)")
