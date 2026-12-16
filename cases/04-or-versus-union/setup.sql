-- Every column that the query filters or joins on is indexed.
CREATE INDEX accounts_no_ix ON accounts (account_no);
CREATE INDEX accounts_customer_ix ON accounts (customer_id);
CREATE INDEX customers_email_ix ON customers (email);
ANALYZE accounts;
ANALYZE customers;
