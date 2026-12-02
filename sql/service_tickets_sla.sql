-- Analytical extraction for student service tickets and SLA monitoring
SELECT
    t.ticket_id,
    t.student_id,
    t.category,
    t.department,
    t.priority,
    t.status,
    t.opened_at,
    t.closed_at,
    t.sla_business_days
FROM service_tickets t
ORDER BY t.opened_at ASC, t.ticket_id ASC;
