-- Active accounts with the owner's name: one lookup query per account.
SELECT a.account_no, customer_name(a.customer_id) AS owner, a.balance
FROM accounts a
WHERE a.status = 'ACTIVE';
