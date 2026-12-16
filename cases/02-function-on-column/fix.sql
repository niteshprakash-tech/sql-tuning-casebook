-- Index the expression that the query searches on.
CREATE INDEX customers_email_lower_ix ON customers (lower(email));
-- Statistics on the expression are only collected by the next ANALYZE.
ANALYZE customers;
