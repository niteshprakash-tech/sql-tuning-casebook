-- Find a payment by the reference number inside its narration.
SELECT txn_id, txn_at, amount, narration
FROM transactions
WHERE narration LIKE '%482915037766%';
