-- ============================================================
-- PostgreSQL initialization script -- Facade Fast user system
-- ============================================================
-- Usage:
--   Option 1 (psql direct execution):
--     psql -U postgres -f init.sql
--
--   Option 2 (step by step):
--     psql -U postgres
--     > CREATE DATABASE facade_fast;
--     > \c facade_fast
--     > \i init.sql
-- ============================================================

-- 1. Create database (if not exists)
--    Note: CREATE DATABASE cannot run inside a transaction block.
--    If running via psql -f, create the database first manually,
--    or run this line separately in psql.
-- CREATE DATABASE facade_fast
--     WITH ENCODING 'UTF8'
--     LC_COLLATE = 'en_US.UTF-8'
--     LC_CTYPE  = 'en_US.UTF-8'
--     TEMPLATE  template0;

-- 2. Connect to the target database before running the statements below
--    (These should be executed in the facade_fast database)

CREATE TABLE IF NOT EXISTS users (
    id              SERIAL        PRIMARY KEY,
    username        VARCHAR(50)   NOT NULL,
    email           VARCHAR(255)  NOT NULL,
    hashed_password VARCHAR(255)  NOT NULL,
    created_at      TIMESTAMP     NOT NULL  DEFAULT NOW(),
    updated_at      TIMESTAMP     NOT NULL  DEFAULT NOW()
);

-- Unique constraints
ALTER TABLE users ADD CONSTRAINT uq_users_username UNIQUE (username);
ALTER TABLE users ADD CONSTRAINT uq_users_email    UNIQUE (email);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_users_username ON users (username);
CREATE INDEX IF NOT EXISTS idx_users_email    ON users (email);

-- 3. Create updated_at auto-update trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_users_updated_at ON users;
CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================
-- Complete
-- ============================================================
