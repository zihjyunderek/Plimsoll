"""db/00_setup.py - create the plimsoll database on the local PostgreSQL and apply db/migrations (Windows, Linux).

    uv run python db/00_setup.py

Needs PostgreSQL installed natively (docs/database_setup.md) and a .env copied from .env.example.
Each step is skipped when already done; migrations are recorded in public._migrations.
"""

from __future__ import annotations

import getpass
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / ".env"

# ── Native PostgreSQL (no Docker): role, database, extensions, migrations ───────
# Runs the `psql` that ships with PostgreSQL (docs/database_setup.md). The superuser
# password comes from POSTGRES_SUPERUSER_PASSWORD in .env, or is asked once; it is never stored.

def read_env(path: Path) -> dict[str, str]:
    env = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()
    return env


def find_psql() -> str:
    found = shutil.which("psql")
    if found:
        return found
    for base in sorted(Path(os.environ.get("ProgramFiles", r"C:\Program Files"), "PostgreSQL").glob("*/bin/psql.exe"), reverse=True):
        return str(base)
    sys.exit("  ! psql not found: install PostgreSQL first (docs/database_setup.md, step 1)")


def psql(sql: str, db: str, env: dict[str, str], superuser: str, password: str, quiet: bool = True) -> str:
    cmd = [find_psql(), "-v", "ON_ERROR_STOP=1", "-X", "-A", "-t", "-h", env.get("PGHOST", "localhost"),
           "-p", env.get("PGPORT", "5432"), "-U", superuser, "-d", db, "-c", sql]
    run_env = dict(os.environ, PGPASSWORD=password)
    out = subprocess.run(cmd, capture_output=True, text=True, env=run_env)
    if out.returncode != 0:
        sys.exit(f"  ! psql failed: {out.stderr.strip()}")
    return out.stdout.strip()


def ensure_database(env: dict[str, str], db: str, owner: str, owner_password: str,
                    extensions: tuple[str, ...] = (), migrations: Path | None = None) -> None:
    superuser = env.get("POSTGRES_SUPERUSER", "postgres")
    su_password = env.get("POSTGRES_SUPERUSER_PASSWORD") or getpass.getpass(f"  Password of the PostgreSQL superuser '{superuser}': ")
    q = lambda s: "'" + s.replace("'", "''") + "'"
    if not psql(f"SELECT 1 FROM pg_roles WHERE rolname = {q(owner)}", "postgres", env, superuser, su_password):
        psql(f'CREATE ROLE "{owner}" LOGIN PASSWORD {q(owner_password)}', "postgres", env, superuser, su_password)
        print(f"  > Role {owner} created")
    if not psql(f"SELECT 1 FROM pg_database WHERE datname = {q(db)}", "postgres", env, superuser, su_password):
        psql(f'CREATE DATABASE "{db}" OWNER "{owner}"', "postgres", env, superuser, su_password)
        print(f"  > Database {db} created")
    for ext in extensions:
        psql(f"CREATE EXTENSION IF NOT EXISTS {ext}", db, env, superuser, su_password)
    if migrations is not None:
        psql("CREATE TABLE IF NOT EXISTS public._migrations (name text PRIMARY KEY, applied_at timestamptz DEFAULT now())", db, env, superuser, su_password)
        done = set(psql("SELECT name FROM public._migrations", db, env, superuser, su_password).split())
        for sql_file in sorted(migrations.glob("*.sql")):
            if sql_file.name in done:
                continue
            psql(sql_file.read_text(encoding="utf-8"), db, env, superuser, su_password)
            psql(f"INSERT INTO public._migrations (name) VALUES ({q(sql_file.name)})", db, env, superuser, su_password)
            print(f"  > Applied {sql_file.name}")
    print(f"  > {db} is ready on {env.get('PGHOST', 'localhost')}:{env.get('PGPORT', '5432')}")


def main() -> None:
    if not ENV.exists():
        sys.exit("  ! .env missing: Copy-Item .env.example .env, then set POSTGRES_PASSWORD")
    env = read_env(ENV)
    ensure_database(env, db="plimsoll", owner="plimsoll_owner", owner_password=env["POSTGRES_PASSWORD"],
                    extensions=(), migrations=ROOT / "db" / "migrations")


if __name__ == "__main__":
    main()
