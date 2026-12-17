-- Every join and filter column is indexed, so a good order is available.
CREATE INDEX customers_email_ix ON customers (email);
CREATE INDEX accounts_customer_ix ON accounts (customer_id);
CREATE INDEX txn_account_ix ON transactions (account_id);
ANALYZE customers;
ANALYZE accounts;
ANALYZE transactions;
