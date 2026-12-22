-- =====================================================================
--  Converts an existing database from US dollars to Nepali rupees and
--  renames the demo logins, without deleting anything.
--
--  Only needed if you created the database before the change to rupees.
--  A new database from schema.sql + seed.sql is already in rupees.
--  Safe to run twice: amounts change only while a 'usd' benchmark exists.
--
--  Rs 140 = $1 is a fixed rate for demo data, not a live exchange rate.
-- =====================================================================

USE business_listing;
SET @rate = 140;
SET @old_safe_updates = @@SQL_SAFE_UPDATES;
SET SQL_SAFE_UPDATES = 0;

ALTER TABLE industry_benchmarks MODIFY unit ENUM('pct', 'hrs', 'usd', 'npr', 'x') NOT NULL DEFAULT 'pct';

START TRANSACTION;
SET @in_dollars = EXISTS (SELECT 1 FROM industry_benchmarks WHERE unit = 'usd');

UPDATE listings
SET asking_price = asking_price * @rate, annual_revenue = annual_revenue * @rate, ebitda = ebitda * @rate,
    description = REPLACE(description, '$14,800', 'Rs 20,72,000')
WHERE @in_dollars;

UPDATE financials
SET revenue = revenue * @rate, ebitda = ebitda * @rate, gross_profit = gross_profit * @rate,
    marketing_spend = marketing_spend * @rate
WHERE @in_dollars;

UPDATE revenue_streams SET amount = amount * @rate WHERE @in_dollars;
UPDATE industry_benchmarks SET value = value * @rate, unit = 'npr' WHERE unit = 'usd';
UPDATE users SET email = REPLACE(email, '@bizanalytics.com', '@bizznalatics.com');
COMMIT;

ALTER TABLE industry_benchmarks MODIFY unit ENUM('pct', 'hrs', 'npr', 'x') NOT NULL DEFAULT 'pct';
SET SQL_SAFE_UPDATES = @old_safe_updates;
