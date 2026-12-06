-- Build a minute-grain datetime dimension from pickup through dropoff.
CREATE OR REPLACE TABLE dates AS
WITH trip_bounds AS (
    SELECT date_trunc(
               'minute',
               MIN(tpep_pickup_datetime AT TIME ZONE 'UTC')
           ) AS start_datetime,
           date_trunc(
               'minute',
               MAX(tpep_dropoff_datetime AT TIME ZONE 'UTC')
           ) AS end_datetime
    FROM yellow_taxi_trips
), datetime_spine AS (
    SELECT generated_datetime::TIMESTAMP AS calendar_datetime
    FROM trip_bounds
    CROSS JOIN LATERAL generate_series(
        start_datetime,
        end_datetime,
        INTERVAL '1 minute'
    ) AS generated(generated_datetime)
), datetime_parts AS (
    SELECT calendar_datetime,
           CAST(calendar_datetime AS DATE) AS calendar_date,
           EXTRACT(YEAR FROM calendar_datetime)::INTEGER AS calendar_year,
           EXTRACT(QUARTER FROM calendar_datetime)::INTEGER AS quarter_number,
           EXTRACT(MONTH FROM calendar_datetime)::INTEGER AS month_number,
           EXTRACT(DAY FROM calendar_datetime)::INTEGER AS day_of_month,
           EXTRACT(DOY FROM calendar_datetime)::INTEGER AS day_of_year,
           EXTRACT(ISODOW FROM calendar_datetime)::INTEGER AS day_of_week_number,
           EXTRACT(WEEK FROM calendar_datetime)::INTEGER AS iso_week_number,
           EXTRACT(HOUR FROM calendar_datetime)::INTEGER AS hour_of_day,
           EXTRACT(MINUTE FROM calendar_datetime)::INTEGER AS minute_of_hour
    FROM datetime_spine
)
SELECT CAST(strftime(calendar_datetime, '%Y%m%d%H%M') AS BIGINT) AS datetime_key,
       calendar_datetime, calendar_date, calendar_year, quarter_number,
       calendar_year::VARCHAR || '-Q' || quarter_number::VARCHAR AS year_quarter,
       month_number,
       CASE month_number
           WHEN 1 THEN 'January' WHEN 2 THEN 'February' WHEN 3 THEN 'March'
           WHEN 4 THEN 'April' WHEN 5 THEN 'May' WHEN 6 THEN 'June'
           WHEN 7 THEN 'July' WHEN 8 THEN 'August' WHEN 9 THEN 'September'
           WHEN 10 THEN 'October' WHEN 11 THEN 'November' ELSE 'December'
       END AS month_name,
       strftime(calendar_date, '%Y-%m') AS year_month,
       day_of_month, day_of_year, iso_week_number, day_of_week_number,
       CASE day_of_week_number
           WHEN 1 THEN 'Monday' WHEN 2 THEN 'Tuesday' WHEN 3 THEN 'Wednesday'
           WHEN 4 THEN 'Thursday' WHEN 5 THEN 'Friday' WHEN 6 THEN 'Saturday'
           ELSE 'Sunday'
       END AS day_name,
       day_of_week_number IN (6, 7) AS is_weekend,
       hour_of_day, minute_of_hour,
       hour_of_day * 60 + minute_of_hour AS minute_of_day,
       CAST(date_trunc('hour', calendar_datetime) AS TIMESTAMP) AS hour_start_datetime,
       CAST(date_trunc('day', calendar_datetime) AS TIMESTAMP) AS day_start_datetime,
       CAST(date_trunc('week', calendar_date) AS DATE) AS week_start_date,
       CAST(date_trunc('month', calendar_date) AS DATE) AS month_start_date,
       make_date(calendar_year, ((quarter_number - 1) * 3) + 1, 1) AS quarter_start_date,
       make_date(calendar_year, 1, 1) AS year_start_date
FROM datetime_parts
ORDER BY calendar_datetime;
