-- Create the database and schema structure
CREATE DATABASE IF NOT EXISTS large_analytics_db;
USE large_analytics_db;

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS main;

-- =========================================================================
-- 1. GENERATE LARGE_USERS TABLE (5 GB / 50,000,000 Rows, 10 Columns)
-- =========================================================================
PRINT 'Generating raw.large_users table (50M rows)...';

CREATE OR REPLACE TABLE raw.large_users AS
SELECT
    id AS user_id,
    'user_' || id::VARCHAR AS username,
    'user_' || id::VARCHAR || '@example.com' AS email,
    -- ~5% nulls in age column to test null imputation
    CASE WHEN (random() < 0.05) THEN NULL ELSE (18 + (random() * 70))::INT END AS age,
    -- Random country from 10 distinct values
    (ARRAY['US', 'CA', 'GB', 'FR', 'DE', 'IN', 'JP', 'BR', 'AU', 'ZA'])[floor(random() * 10)::INT + 1] AS country,
    -- Signup date between 2020-01-01 and 2026-01-01
    '2020-01-01'::DATE + (random() * 2191)::INT AS signup_date,
    (random() < 0.85)::BOOLEAN AS is_active,
    -- Random subscription tier
    (ARRAY['free', 'basic', 'premium', 'enterprise'])[floor(random() * 4)::INT + 1] AS subscription_tier,
    (random() * 10000.0)::DOUBLE AS lifetime_value,
    '2020-01-01 00:00:00'::TIMESTAMP + (random() * 189302400)::INTERVAL AS last_login
FROM range(1, 50000000 + 1) t(id);


-- =========================================================================
-- 2. GENERATE LARGE_EVENTS TABLE (10 GB / 100,000,000 Rows, 10 Columns)
-- =========================================================================
PRINT 'Generating raw.large_events table (100M rows)...';

CREATE OR REPLACE TABLE raw.large_events AS
SELECT
    id AS event_id,
    -- Map user_id randomly to one of the 50,000,000 users
    floor(random() * 50000000)::BIGINT + 1 AS user_id,
    (ARRAY['click', 'view', 'purchase', 'login', 'logout'])[floor(random() * 5)::INT + 1] AS event_type,
    '2020-01-01 00:00:00'::TIMESTAMP + (random() * 189302400)::INTERVAL AS timestamp,
    -- Amount only populated for purchase events
    CASE WHEN event_type = 'purchase' THEN (random() * 500.0)::DOUBLE ELSE NULL END AS amount,
    (ARRAY['desktop', 'mobile', 'tablet', 'smart_tv'])[floor(random() * 4)::INT + 1] AS device,
    md5(random()::VARCHAR) AS session_id,
    (ARRAY['/home', '/search', '/product', '/cart', '/checkout'])[floor(random() * 5)::INT + 1] AS page_path,
    (random() * 120000)::INT AS duration_ms,
    (floor(random() * 223)::INT + 1)::VARCHAR || '.' || floor(random() * 255)::INT::VARCHAR || '.' || floor(random() * 255)::INT::VARCHAR || '.' || floor(random() * 255)::INT::VARCHAR AS ip_address
FROM range(1, 100000000 + 1) t(id);

-- Verify row counts
SELECT count(*) AS users_count FROM raw.large_users;
SELECT count(*) AS events_count FROM raw.large_events;
