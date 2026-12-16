-- Emails are stored in mixed case, so the lookup ignores case.
SELECT customer_id, full_name, email
FROM customers
WHERE lower(email) = 'customer000131@example.com';
