-- Branch search box: find accounts by account number or by the owner's email.
SELECT a.account_id, a.account_no, c.full_name
FROM accounts a
JOIN customers c ON c.customer_id = a.customer_id
WHERE a.account_no = '00080000000143'
   OR c.email = 'Customer000131@Example.com';
