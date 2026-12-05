-- =============================================================================
-- Dynamic Calendar Dimension Table Query
-- Dialect: SQLite 3 / ANSI SQL Compatible
-- Description: Generates a rolling 4-year dynamic calendar (current year + 3 prior)
--              with dimensional attributes, week anchors, and reporting flags.
--              Written CTE-first with minimal layering and zero nested subqueries.
-- =============================================================================

WITH RECURSIVE
-- -----------------------------------------------------------------------------
-- CTE 1: Calendar Boundaries & Dynamic Anchors
-- Precomputes start/end dates and execution-relative boundaries in a single row.
-- Uses 'localtime' to ensure day boundaries match the system clock at query runtime.
-- Minimizes repeated system calls and eliminates nested subqueries.
-- -----------------------------------------------------------------------------
calendar_bounds AS (
    SELECT
        -- Calendar start: January 1st, 3 years prior to current year (e.g. 2023-01-01)
        date('now', 'localtime', 'start of year', '-3 years')            AS calendar_start,
        -- Calendar end: December 31st of current year (e.g. 2026-12-31)
        date('now', 'localtime', 'start of year', '+1 year', '-1 day')   AS calendar_end,
        -- Current year anchor: January 1st of current year
        date('now', 'localtime', 'start of year')                        AS current_year_start,
        -- Current date (today)
        date('now', 'localtime')                                         AS today_date,
        -- Yesterday (YTD ceiling)
        date('now', 'localtime', '-1 day')                               AS yesterday_date,
        -- Tomorrow (Future date floor)
        date('now', 'localtime', '+1 day')                               AS tomorrow_date
),

-- -----------------------------------------------------------------------------
-- CTE 2: Recursive Date Generator
-- Generates a contiguous sequence of calendar dates from calendar_start to calendar_end.
-- -----------------------------------------------------------------------------
date_series(d) AS (
    SELECT calendar_start 
    FROM calendar_bounds
    
    UNION ALL
    
    SELECT date(d, '+1 day')
    FROM date_series, calendar_bounds
    WHERE d < calendar_bounds.calendar_end
),

-- -----------------------------------------------------------------------------
-- CTE 3: Calendar Dimension Attributes & Metrics
-- Computes dimensional projections, date math, and reporting flags.
-- Cross-joins calendar_bounds to avoid subqueries in CASE statements.
-- -----------------------------------------------------------------------------
calendar_metrics AS (
    SELECT
        -- 1. DateKey: Integer surrogate key in YYYYMMDD format
        CAST(strftime('%Y%m%d', d) AS INTEGER)              AS datekey,

        -- 2. Date: Standard ISO 8601 formatted date (YYYY-MM-DD)
        d                                                   AS date,

        -- 3. Month Number: Integer month (1 to 12)
        CAST(strftime('%m', d) AS INTEGER)                  AS monthnum,

        -- 4. Month Name: English full month name
        CASE strftime('%m', d)
            WHEN '01' THEN 'January'
            WHEN '02' THEN 'February'
            WHEN '03' THEN 'March'
            WHEN '04' THEN 'April'
            WHEN '05' THEN 'May'
            WHEN '06' THEN 'June'
            WHEN '07' THEN 'July'
            WHEN '08' THEN 'August'
            WHEN '09' THEN 'September'
            WHEN '10' THEN 'October'
            WHEN '11' THEN 'November'
            WHEN '12' THEN 'December'
        END                                                 AS monthname,

        -- 5. Start of Month: First day of the calendar month (YYYY-MM-01)
        date(d, 'start of month')                           AS start_of_month,

        -- 6. Year: 4-digit calendar year as integer
        CAST(strftime('%Y', d) AS INTEGER)                  AS year,

        -- 7. Start of Year: First day of the calendar year (YYYY-01-01)
        date(d, 'start of year')                            AS start_of_year,

        -- 8. Start of Week: Sunday-based week start (subtracts day-of-week 0-6)
        date(d, '-' || strftime('%w', d) || ' days')        AS start_of_week,

        -- 9. Start of ISO Week: Monday-based ISO 8601 week start (subtracts ((%w + 6) % 7) days)
        date(d, '-' || ((strftime('%w', d) + 6) % 7) || ' days') AS start_of_iso_week,

        -- 10. First Fiscal Monday: Flags 1 when date is Monday and its 7-day week contains the 1st of a month
        CASE 
            WHEN strftime('%w', d) = '1' 
                 AND (strftime('%d', d) = '01' OR strftime('%m', d) != strftime('%m', date(d, '+6 days')))
            THEN 1 
            ELSE 0 
        END                                                 AS first_fiscal_monday,

        -- 11. Year to Date Flag: 1 for dates in current year from Jan 1 through yesterday (now - 1 day)
        CASE 
            WHEN d >= b.current_year_start AND d <= b.yesterday_date
            THEN 1 
            ELSE 0 
        END                                                 AS year_to_date_flag,

        -- 12. Future Date: 1 for dates starting tomorrow (now + 1 day) through end of calendar
        CASE 
            WHEN d >= b.tomorrow_date
            THEN 1 
            ELSE 0 
        END                                                 AS future_date

    FROM date_series
    CROSS JOIN calendar_bounds b
)

-- -----------------------------------------------------------------------------
-- Final Projection: Sorted chronologically
-- -----------------------------------------------------------------------------
SELECT
    datekey,
    date,
    monthnum,
    monthname,
    start_of_month,
    year,
    start_of_year,
    start_of_week,
    start_of_iso_week,
    first_fiscal_monday,
    year_to_date_flag,
    future_date
FROM calendar_metrics
ORDER BY date ASC;
