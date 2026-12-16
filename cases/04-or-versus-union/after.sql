SELECT a.account_id, a.account_no, c.full_name
FROM accounts a
JOIN customers c ON c.customer_id = a.customer_id
WHERE a.account_no = '00080000000143'
UNION
SELECT a.account_id, a.account_no, c.full_name
FROM accounts a
JOIN customers c ON c.customer_id = a.customer_id
WHERE c.email = 'Customer000131@Example.com';
