-- Base schema shared by every case.
--
-- Only primary keys and one unique key are created here. Secondary indexes are
-- left out on purpose: adding the right one is the fix in several cases.
-- Everything lives in its own schema, so a reload never touches other objects.

DROP SCHEMA IF EXISTS casebook CASCADE;
CREATE SCHEMA casebook;
SET search_path TO casebook;

CREATE TABLE branches (
    branch_id    integer      PRIMARY KEY,
    branch_code  char(6)      NOT NULL UNIQUE,
    region       varchar(10)  NOT NULL
);

CREATE TABLE customers (
    customer_id  integer      PRIMARY KEY,
    full_name    varchar(60)  NOT NULL,
    email        varchar(80)  NOT NULL,   -- stored in mixed case, as users typed it
    created_on   date         NOT NULL
);

CREATE TABLE accounts (
    account_id   integer        PRIMARY KEY,
    account_no   varchar(14)    NOT NULL, -- digits only, but held as text (leading zeros)
    customer_id  integer        NOT NULL REFERENCES customers,
    branch_id    integer        NOT NULL REFERENCES branches,
    account_type varchar(10)    NOT NULL CHECK (account_type IN ('SAVINGS', 'CURRENT', 'LOAN')),
    status       varchar(10)    NOT NULL CHECK (status IN ('ACTIVE', 'DORMANT', 'CLOSED')),
    balance      numeric(14, 2) NOT NULL
);

CREATE TABLE transactions (
    txn_id       bigint         PRIMARY KEY,
    account_id   integer        NOT NULL REFERENCES accounts,
    txn_at       timestamp      NOT NULL,
    channel      varchar(10)    NOT NULL CHECK (channel IN ('UPI', 'NEFT', 'ATM', 'BRANCH', 'RTGS')),
    dr_cr        char(1)        NOT NULL CHECK (dr_cr IN ('D', 'C')),
    amount       numeric(14, 2) NOT NULL CHECK (amount > 0),
    status       varchar(10)    NOT NULL CHECK (status IN ('SUCCESS', 'FAILED', 'PENDING')),
    narration    varchar(80)    NOT NULL
);
