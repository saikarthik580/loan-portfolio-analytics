-- ================================================================
-- NBFC Loan Portfolio Risk Analytics — SQL Queries
-- Author: Data Analyst Portfolio Project
-- Database: nbfc_lending (PostgreSQL 18.2)
-- Tables: dim_dates, dim_geography, dim_products, dim_borrowers,
--         fact_loans, fact_payments
-- ================================================================


-- ================================================================
-- Query 1: Portfolio Overview Dashboard
-- Purpose: Morning snapshot — AUM, active loans, NPA rate
-- ================================================================
SELECT 
    ROUND(SUM(current_outstanding) / 10000000, 2) AS aum_crore,
    SUM(CASE WHEN loan_status = 'Active' THEN 1 ELSE 0 END) AS active_loans,
    SUM(CASE WHEN loan_status = 'Closed' THEN 1 ELSE 0 END) AS closed_loans,
    SUM(CASE WHEN current_dpd > 90 AND loan_status = 'Active' THEN 1 ELSE 0 END) AS npa_count,
    ROUND(SUM(CASE WHEN current_dpd > 90 AND loan_status = 'Active' THEN 1 ELSE 0 END)::NUMERIC 
        / SUM(CASE WHEN loan_status = 'Active' THEN 1 ELSE 0 END) * 100, 2) AS npa_rate,
    ROUND(AVG(principal_amount), 0) AS avg_ticket_size
FROM fact_loans;


-- ================================================================
-- Query 2: Monthly Disbursement Trend with MoM Growth
-- Purpose: Track lending volume over time, identify seasonal patterns
-- Key concept: LAG() window function for month-over-month comparison
-- ================================================================
SELECT 
    TO_CHAR(disbursement_date, 'YYYY-MM') AS month, 
    COUNT(*) AS loans_by_month, 
    ROUND(SUM(principal_amount) / 100000, 1) AS amount_lakhs, 
    ROUND(
        (SUM(principal_amount) - LAG(SUM(principal_amount)) OVER (ORDER BY TO_CHAR(disbursement_date, 'YYYY-MM'))) 
        / LAG(SUM(principal_amount)) OVER (ORDER BY TO_CHAR(disbursement_date, 'YYYY-MM')) * 100
    , 1) AS mom_growth
FROM fact_loans 
GROUP BY TO_CHAR(disbursement_date, 'YYYY-MM') 
ORDER BY month;


-- ================================================================
-- Query 3: Product-wise Performance
-- Purpose: Compare products on volume, ticket size, risk, and pricing
-- Key concept: JOIN fact to dimension, GROUP BY with CASE WHEN
-- ================================================================
SELECT 
    p.product_name,
    COUNT(*) AS total_loans,
    ROUND(SUM(l.principal_amount) / 10000000, 2) AS disbursed_crore,
    ROUND(AVG(l.principal_amount), 0) AS avg_ticket,
    ROUND(AVG(l.interest_rate), 2) AS avg_rate,
    ROUND(SUM(CASE WHEN l.current_dpd > 90 AND l.loan_status = 'Active' THEN 1 ELSE 0 END)::NUMERIC 
        / SUM(CASE WHEN l.loan_status = 'Active' THEN 1 ELSE 0 END) * 100, 2) AS npa_rate,
    ROUND(AVG(l.current_dpd), 1) AS avg_dpd
FROM fact_loans l
JOIN dim_products p ON l.product_key = p.product_key
GROUP BY p.product_name
ORDER BY total_loans DESC;


-- ================================================================
-- Query 4: Geographic Risk Analysis
-- Purpose: Identify high-risk cities and regions
-- Key concept: Multi-table JOIN (fact + 2 dimensions)
-- ================================================================
SELECT 
    g.city, g.state, g.tier,
    COUNT(*) AS total_loans,
    ROUND(SUM(l.current_outstanding) / 10000000, 1) AS aum_crore,
    ROUND(SUM(CASE WHEN l.current_dpd > 90 AND l.loan_status = 'Active' THEN 1 ELSE 0 END)::NUMERIC 
        / SUM(CASE WHEN l.loan_status = 'Active' THEN 1 ELSE 0 END) * 100, 2) AS npa_rate,
    ROUND(AVG(b.bureau_score), 0) AS avg_bureau_score
FROM fact_loans l
JOIN dim_geography g ON l.geography_key = g.geography_key
JOIN dim_borrowers b ON l.borrower_key = b.borrower_key
GROUP BY g.city, g.state, g.tier
ORDER BY total_loans DESC;


-- ================================================================
-- Query 5: Collection Efficiency by Month
-- Purpose: Track how much of due amount is actually collected
-- Key concept: SUM ratio as percentage
-- ================================================================
SELECT 
    TO_CHAR(due_date, 'YYYY-MM') AS month,
    ROUND(SUM(amount_due), 1) AS total_amount_due,
    ROUND(SUM(amount_paid), 1) AS total_amount_collected,
    ROUND(SUM(amount_paid) / SUM(amount_due) * 100, 1) AS collection_efficiency
FROM fact_payments
GROUP BY TO_CHAR(due_date, 'YYYY-MM')
ORDER BY month;


-- ================================================================
-- Query 6: Borrower Risk Segmentation
-- Purpose: Cross-tabulate risk category with employment type
-- Key concept: Multi-dimension GROUP BY for segmentation
-- ================================================================
SELECT 
    b.risk_category, 
    b.employment_type, 
    COUNT(*) AS borrower_count,
    ROUND(AVG(b.income_monthly), 0) AS avg_income,
    ROUND(AVG(b.bureau_score), 0) AS avg_score,
    ROUND(SUM(CASE WHEN l.current_dpd > 90 AND l.loan_status = 'Active' THEN 1 ELSE 0 END)::NUMERIC 
        / SUM(CASE WHEN l.loan_status = 'Active' THEN 1 ELSE 0 END) * 100, 2) AS npa_rate
FROM dim_borrowers b
JOIN fact_loans l ON l.borrower_key = b.borrower_key
GROUP BY b.risk_category, b.employment_type
ORDER BY b.risk_category, b.employment_type;


-- ================================================================
-- Query 7: Vintage Analysis (Cohort NPA at MOB 3, 6, 9, 12)
-- Purpose: Track loan quality by disbursement cohort over time
-- Key concept: CTE, CASE WHEN inside AVG for conditional metrics
-- ================================================================
WITH loan_vintage AS (
    SELECT 
        TO_CHAR(disbursement_date, 'YYYY-MM') AS vintage_month,
        (EXTRACT(YEAR FROM '2024-12-31'::DATE) - EXTRACT(YEAR FROM disbursement_date)) * 12 
            + EXTRACT(MONTH FROM '2024-12-31'::DATE) - EXTRACT(MONTH FROM disbursement_date) AS mob,
        CASE WHEN current_dpd > 90 THEN 1 ELSE 0 END AS is_npa
    FROM fact_loans
    WHERE loan_status = 'Active'
)
SELECT 
    vintage_month,
    COUNT(*) AS total_loans,
    ROUND(AVG(CASE WHEN mob >= 3 THEN is_npa END) * 100, 2) AS npa_mob3,
    ROUND(AVG(CASE WHEN mob >= 6 THEN is_npa END) * 100, 2) AS npa_mob6,
    ROUND(AVG(CASE WHEN mob >= 9 THEN is_npa END) * 100, 2) AS npa_mob9,
    ROUND(AVG(CASE WHEN mob >= 12 THEN is_npa END) * 100, 2) AS npa_mob12
FROM loan_vintage
GROUP BY vintage_month
ORDER BY vintage_month;


-- ================================================================
-- Query 8: Payment Mode Analysis
-- Purpose: Compare collection channels by volume and bounce rate
-- Key concept: NULL handling (unpaid EMIs have no payment mode)
-- ================================================================
SELECT 
    payment_mode, 
    COUNT(*) AS total_payments,
    ROUND(SUM(amount_paid), 0) AS total_amount_collected,
    ROUND(SUM(CASE WHEN payment_status = 'Bounced' THEN 1 ELSE 0 END)::NUMERIC / COUNT(*) * 100, 1) AS bounce_rate,
    ROUND(AVG(days_late), 1) AS avg_days_late
FROM fact_payments
GROUP BY payment_mode
ORDER BY total_payments DESC;


-- ================================================================
-- Query 9: Bounce Rate Trend by Month
-- Purpose: Monitor payment failure trend over time
-- Key concept: Time-series analysis with conditional aggregation
-- ================================================================
SELECT 
    TO_CHAR(due_date, 'YYYY-MM') AS month,
    COUNT(*) AS total_payments,
    SUM(CASE WHEN payment_status = 'Bounced' THEN 1 ELSE 0 END) AS bounced_count,
    ROUND(SUM(CASE WHEN payment_status = 'Bounced' THEN 1 ELSE 0 END)::NUMERIC / COUNT(*) * 100, 2) AS bounce_rate
FROM fact_payments
GROUP BY TO_CHAR(due_date, 'YYYY-MM')
ORDER BY month;


-- ================================================================
-- Query 10: Borrower 360 View
-- Purpose: Complete profile of a single borrower — personal info,
--          loan summary, and payment behavior in one view
-- Key concept: Multiple CTEs, CROSS JOIN, parameterized query
-- Usage: Change 'BRW-000006' to any borrower_id
-- ================================================================
WITH borrower_info AS (
    SELECT borrower_key, borrower_id, full_name, age, gender, 
           employment_type, income_monthly, bureau_score, risk_category
    FROM dim_borrowers
    WHERE borrower_id = 'BRW-000006'
),
loan_summary AS (
    SELECT 
        l.borrower_key,
        COUNT(*) AS total_loans,
        ROUND(SUM(l.principal_amount), 0) AS total_principal,
        ROUND(SUM(l.current_outstanding), 0) AS total_outstanding,
        ROUND(SUM(l.total_paid), 0) AS total_paid,
        ROUND(AVG(l.current_dpd), 1) AS avg_dpd,
        MAX(l.current_dpd) AS max_dpd
    FROM fact_loans l
    JOIN borrower_info b ON l.borrower_key = b.borrower_key
    GROUP BY l.borrower_key
),
payment_summary AS (
    SELECT 
        COUNT(*) AS total_payments,
        SUM(CASE WHEN p.payment_status = 'Bounced' THEN 1 ELSE 0 END) AS bounced_count,
        SUM(CASE WHEN p.payment_status = 'Paid' THEN 1 ELSE 0 END) AS paid_count,
        ROUND(AVG(p.days_late), 1) AS avg_days_late
    FROM fact_payments p
    JOIN fact_loans l ON p.loan_id = l.loan_id
    JOIN borrower_info b ON l.borrower_key = b.borrower_key
)
SELECT 
    bi.borrower_id, bi.full_name, bi.age, bi.gender,
    bi.employment_type, bi.income_monthly, bi.bureau_score, bi.risk_category,
    ls.total_loans, ls.total_principal, ls.total_outstanding, ls.total_paid,
    ls.avg_dpd, ls.max_dpd,
    ps.total_payments, ps.bounced_count, ps.paid_count, ps.avg_days_late
FROM borrower_info bi
LEFT JOIN loan_summary ls ON bi.borrower_key = ls.borrower_key
CROSS JOIN payment_summary ps;
