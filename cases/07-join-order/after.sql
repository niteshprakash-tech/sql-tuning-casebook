SELECT c.full_name, a.account_no, t.txn_id, t.txn_at, t.amount
FROM transactions t
JOIN accounts a ON a.account_id = t.account_id
JOIN customers c ON c.customer_id = a.customer_id
WHERE c.email = 'Customer000131@Example.com';
