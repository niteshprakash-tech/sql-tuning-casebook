SELECT a.account_no, c.full_name::text AS owner, a.balance
FROM accounts a
JOIN customers c ON c.customer_id = a.customer_id
WHERE a.status = 'ACTIVE';
