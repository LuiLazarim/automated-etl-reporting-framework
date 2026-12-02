-- Analytical extraction for student enrollments joined with program metadata
SELECT
    e.enrollment_id,
    e.student_id,
    e.term_code,
    e.campus,
    e.shift,
    e.entry_channel,
    e.student_type,
    e.enrollment_status,
    e.enrollment_date,
    p.program_code,
    p.program_name,
    p.degree_type,
    p.monthly_tuition
FROM enrollments e
LEFT JOIN programs p
    ON p.program_code = e.program_code
ORDER BY e.enrollment_date DESC, e.enrollment_id ASC;
