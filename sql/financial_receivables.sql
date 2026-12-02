-- Analytical extraction for tuition receivables and payment behavior
SELECT
    r.invoice_id,
    r.student_id,
    r.program_code,
    r.due_date,
    r.payment_date,
    r.gross_amount,
    r.scholarship_discount,
    r.net_amount,
    r.payment_method,
    r.payment_status
FROM receivables r
ORDER BY r.due_date ASC, r.invoice_id ASC;
