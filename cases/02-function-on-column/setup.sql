-- There is an index on email, but the query cannot use it.
CREATE INDEX customers_email_ix ON customers (email);
ANALYZE customers;
