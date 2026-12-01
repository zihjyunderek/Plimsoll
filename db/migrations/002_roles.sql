-- 002_roles.sql: least privilege. Applications never connect as the owner.
--   plimsoll_reader  read-only (API, dashboards)
--   plimsoll_writer  loads prices and positions, writes risk runs; cannot change the schema
-- Login roles are created at deploy time with passwords from the environment, e.g.
--   CREATE ROLE plimsoll_api LOGIN PASSWORD '...' IN ROLE plimsoll_reader;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

CREATE ROLE plimsoll_reader NOLOGIN;
CREATE ROLE plimsoll_writer NOLOGIN;

GRANT USAGE ON SCHEMA plimsoll TO plimsoll_reader, plimsoll_writer;
GRANT SELECT ON ALL TABLES IN SCHEMA plimsoll TO plimsoll_reader;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA plimsoll TO plimsoll_writer;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA plimsoll TO plimsoll_writer;

ALTER DEFAULT PRIVILEGES IN SCHEMA plimsoll GRANT SELECT ON TABLES TO plimsoll_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA plimsoll GRANT SELECT, INSERT, UPDATE ON TABLES TO plimsoll_writer;
ALTER DEFAULT PRIVILEGES IN SCHEMA plimsoll GRANT USAGE ON SEQUENCES TO plimsoll_writer;
