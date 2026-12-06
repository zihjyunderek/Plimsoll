# Database setup — Plimsoll

The risk engine's prices, positions, and runs; applications connect through `plimsoll_reader` / `plimsoll_writer`, never as the owner.

## 1. Install once per computer (Windows)

1. Download the PostgreSQL 17 installer for Windows x86-64 from the EDB page linked on postgresql.org/download/windows and run it: keep the default port 5432, set the superuser (`postgres`) password and store it in your password manager, tick **Stack Builder**.
2. PostGIS is not needed for this database (other repos on this computer may use it).
3. Add `C:\Program Files\PostgreSQL\17\bin` to PATH, open a new PowerShell, check: `psql --version`.
4. Local only: in `C:\Program Files\PostgreSQL\17\data\postgresql.conf` keep `listen_addresses = 'localhost'`; restart the service (`Restart-Service postgresql-x64-17`).

Linux / WSL: `sudo apt install postgresql-17 postgresql-17-postgis-3`.

## 2. This repo's database

```powershell
Copy-Item .env.example .env          # set PGUSER, PGPASSWORD, PGDATABASE, PGPORT=5432
uv run python db/00_setup.py         # creates the role and database, applies db/migrations
```

| Item | Value |
| --- | --- |
| Database / role | `plimsoll` / `plimsoll_owner` |
| Schema file | `db/migrations/*.sql` (applied in order by `db/00_setup.py`) |
| Loader | the engine's loaders (`plimsoll` CLI) |
| Data in the database | prices, positions, risk runs |

## 3. Daily use

| Task | Command |
| --- | --- |
| Open a SQL prompt | `psql -d plimsoll` |
| Check the service | `Get-Service postgresql*` |
| Back up | `pg_dump -Fc -d plimsoll -f backup/plimsoll_YYYY-MM-DD.dump` (gitignored: the dump is the only copy) |
| Restore | `pg_restore -d plimsoll backup/plimsoll_YYYY-MM-DD.dump` |

## 4. Troubleshooting

| Symptom | Fix |
| --- | --- |
| `psql` not found | PATH (step 1.3), then a new terminal |
| `password authentication failed` | `.env` values; the role was created by `00_setup.py` |
| `could not open extension control file "postgis"` | PostGIS bundle not installed for this PostgreSQL version (step 1.2) |
| Port 5432 in use | Another PostgreSQL install; `Get-Service postgresql*` and keep one |
