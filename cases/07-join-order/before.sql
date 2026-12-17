-- One customer's transactions. The CTE joins the two big tables first.
WITH account_txns AS MATERIALIZED (
    SELECT a.customer_id, a.account_no, t.txn_id, t.txn_at, t.amount
    FROM transactions t
    JOIN accounts a ON a.account_id = t.account_id
)
SELECT c.full_name, x.account_no, x.txn_id, x.txn_at, x.amount
FROM account_txns x
JOIN customers c ON c.customer_id = x.customer_id
WHERE c.email = 'Customer000131@Example.com';
