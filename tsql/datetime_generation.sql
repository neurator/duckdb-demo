-- Build a minute-grain datetime dimension from pickup through dropoff.
SET NOCOUNT ON;
DECLARE @start_datetime datetime2(0) = '2023-01-01T00:00:00';
DECLARE @end_datetime datetime2(0) = '2023-01-01T23:59:00';
;WITH datetime_spine AS (
    SELECT @start_datetime AS calendar_datetime
    WHERE @start_datetime <= @end_datetime
    UNION ALL
    SELECT DATEADD(minute, 1, calendar_datetime)
    FROM datetime_spine
    WHERE calendar_datetime < @end_datetime
), datetime_parts AS (
    SELECT calendar_datetime,
           CAST(calendar_datetime AS date) AS calendar_date,
           YEAR(calendar_datetime) AS calendar_year,
           DATEPART(QUARTER, calendar_datetime) AS quarter_number,
           MONTH(calendar_datetime) AS month_number,
           DAY(calendar_datetime) AS day_of_month,
           DATEPART(DAYOFYEAR, calendar_datetime) AS day_of_year,
           DATEPART(ISO_WEEK, calendar_datetime) AS iso_week_number,
           (DATEDIFF(day, CONVERT(date, '19000101', 112), CAST(calendar_datetime AS date)) % 7) + 1 AS day_of_week_number,
           DATEPART(HOUR, calendar_datetime) AS hour_of_day,
           DATEPART(MINUTE, calendar_datetime) AS minute_of_hour
    FROM datetime_spine
)
SELECT CAST(CONVERT(char(8), calendar_datetime, 112)
            + RIGHT('0' + CONVERT(varchar(2), hour_of_day), 2)
            + RIGHT('0' + CONVERT(varchar(2), minute_of_hour), 2) AS bigint) AS datetime_key,
       calendar_datetime, calendar_date, calendar_year, quarter_number,
       CONCAT(calendar_year, '-Q', quarter_number) AS year_quarter,
       month_number,
       CASE month_number
           WHEN 1 THEN 'January' WHEN 2 THEN 'February' WHEN 3 THEN 'March'
           WHEN 4 THEN 'April' WHEN 5 THEN 'May' WHEN 6 THEN 'June'
           WHEN 7 THEN 'July' WHEN 8 THEN 'August' WHEN 9 THEN 'September'
           WHEN 10 THEN 'October' WHEN 11 THEN 'November' ELSE 'December'
       END AS month_name,
       CONCAT(calendar_year, '-', RIGHT('0' + CONVERT(varchar(2), month_number), 2)) AS year_month,
       day_of_month, day_of_year, iso_week_number, day_of_week_number,
       CASE day_of_week_number
           WHEN 1 THEN 'Monday' WHEN 2 THEN 'Tuesday' WHEN 3 THEN 'Wednesday'
           WHEN 4 THEN 'Thursday' WHEN 5 THEN 'Friday' WHEN 6 THEN 'Saturday'
           ELSE 'Sunday'
       END AS day_name,
       CONVERT(bit, CASE WHEN day_of_week_number IN (6, 7) THEN 1 ELSE 0 END) AS is_weekend,
       hour_of_day, minute_of_hour,
       hour_of_day * 60 + minute_of_hour AS minute_of_day,
       DATEADD(minute, -minute_of_hour, calendar_datetime) AS hour_start_datetime,
       CAST(calendar_date AS datetime2(0)) AS day_start_datetime,
       DATEADD(day, 1 - day_of_week_number, calendar_date) AS week_start_date,
       DATEFROMPARTS(calendar_year, month_number, 1) AS month_start_date,
       DATEFROMPARTS(calendar_year, ((quarter_number - 1) * 3) + 1, 1) AS quarter_start_date,
       DATEFROMPARTS(calendar_year, 1, 1) AS year_start_date
FROM datetime_parts
ORDER BY calendar_datetime
OPTION (MAXRECURSION 0);
