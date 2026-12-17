-- A tidy-looking helper that hides one query per call.
CREATE FUNCTION customer_name(p_customer_id integer) RETURNS text
LANGUAGE plpgsql STABLE AS $$
BEGIN
    RETURN (SELECT full_name FROM customers WHERE customer_id = p_customer_id);
END
$$;
