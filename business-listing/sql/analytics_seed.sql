-- =====================================================================
--  Bizznalatics - DEMO sales, stock, ads, emails and reviews
--  Run AFTER analytics.sql. All figures here are invented for the demo
--  account jonathan@bizznalatics.com. No other account is changed.
--  It makes two years of data that end on the day you run it. MD5 is used
--  as a dice roll that gives the same number every time for the same day.
-- =====================================================================

USE business_listing;
START TRANSACTION;

INSERT INTO products (business_id, name, unit_price, unit_cost, stock, lead_days)
SELECT b.id, p.name, p.price, p.cost, p.stock, p.lead_days
FROM businesses b
JOIN users u ON u.id = b.owner_id AND u.email = 'jonathan@bizznalatics.com'
JOIN (          SELECT 'POS Terminal' AS name,       48500 AS price, 33000 AS cost, 118 AS stock, 21 AS lead_days
      UNION ALL SELECT 'Business Laptop',           118000, 97000,  96, 14
      UNION ALL SELECT 'Receipt Printer',            14500,  9200, 210, 14
      UNION ALL SELECT 'CCTV Camera Kit',            32000, 22500, 164, 21
      UNION ALL SELECT 'Barcode Scanner',             6800,  4100, 131, 10
      UNION ALL SELECT 'Wi-Fi Router',                9200,  6100, 402, 10
      UNION ALL SELECT 'Fingerprint Attendance',     16800, 11200, 148, 14
      UNION ALL SELECT 'Label Printer',              19500, 13800,  88, 14
      UNION ALL SELECT 'Cash Drawer',                 8900,  5600, 460, 14
      UNION ALL SELECT 'Desk Phone',                  7400,  5300, 385, 21) p;

INSERT INTO sales (business_id, product_id, sold_on, channel, payment_method, quantity, unit_price, unit_cost)
WITH RECURSIVE days (ago) AS (
    SELECT 0 UNION ALL SELECT ago + 1 FROM days WHERE ago < 729
),
demand (name, per_day, growth) AS (          -- units a day now, and yearly growth
              SELECT 'POS Terminal', 9.0, 0.45
    UNION ALL SELECT 'Business Laptop', 3.4, 0.20
    UNION ALL SELECT 'Receipt Printer', 10.0, 0.25
    UNION ALL SELECT 'CCTV Camera Kit', 4.4, 0.35
    UNION ALL SELECT 'Barcode Scanner', 14.0, 0.40
    UNION ALL SELECT 'Wi-Fi Router', 8.0, 0.05
    UNION ALL SELECT 'Fingerprint Attendance', 3.8, 0.15
    UNION ALL SELECT 'Label Printer', 2.2, 0.10
    UNION ALL SELECT 'Cash Drawer', 2.6, -0.45
    UNION ALL SELECT 'Desk Phone', 1.2, -0.65
),
channels (channel, share) AS (
              SELECT 'store', 0.38 UNION ALL SELECT 'website', 0.24 UNION ALL SELECT 'email', 0.13
    UNION ALL SELECT 'facebook', 0.12 UNION ALL SELECT 'google', 0.08 UNION ALL SELECT 'tiktok', 0.05
),
rolls AS (
    SELECT p.business_id, p.id AS product_id, p.unit_price, p.unit_cost, c.channel,
           CURDATE() - INTERVAL d.ago DAY AS sold_on,
           m.per_day * c.share
             * GREATEST(1 - m.growth * d.ago / 365, 0.25)
             * CASE WHEN DAYOFWEEK(CURDATE() - INTERVAL d.ago DAY) = 7 THEN 0.55 ELSE 1.07 END   -- Saturday is the day off
             * CASE WHEN DATE_FORMAT(CURDATE() - INTERVAL d.ago DAY, '%m%d')
                         BETWEEN '0925' AND '1025' THEN 1.35 ELSE 1 END                          -- Dashain and Tihar shopping
             AS expected,
           CONV(LEFT(MD5(CONCAT('q', d.ago, p.name, c.channel)), 8), 16, 10) / 4294967296 AS dice_quantity,
           CONV(LEFT(MD5(CONCAT('p', d.ago, p.name, c.channel)), 8), 16, 10) / 4294967296 AS dice_payment
    FROM days d
    JOIN products p
    JOIN businesses b ON b.id = p.business_id
    JOIN users u ON u.id = b.owner_id AND u.email = 'jonathan@bizznalatics.com'
    JOIN demand m ON m.name = p.name
    CROSS JOIN channels c
)
SELECT business_id, product_id, sold_on, channel,
       CASE WHEN channel = 'store' THEN
                CASE WHEN dice_payment < 0.42 THEN 'cash' WHEN dice_payment < 0.62 THEN 'esewa'
                     WHEN dice_payment < 0.73 THEN 'khalti' WHEN dice_payment < 0.89 THEN 'fonepay' ELSE 'card' END
            ELSE
                CASE WHEN dice_payment < 0.38 THEN 'esewa' WHEN dice_payment < 0.63 THEN 'khalti'
                     WHEN dice_payment < 0.79 THEN 'cash' WHEN dice_payment < 0.89 THEN 'card' ELSE 'bank' END
       END,
       FLOOR(expected + dice_quantity), unit_price, unit_cost
FROM rolls
WHERE FLOOR(expected + dice_quantity) > 0;

INSERT INTO ad_spend (business_id, platform, spent_on, amount, clicks)
WITH RECURSIVE days (ago) AS (
    SELECT 0 UNION ALL SELECT ago + 1 FROM days WHERE ago < 729
),
rolls AS (
    SELECT b.id AS business_id, a.platform, CURDATE() - INTERVAL d.ago DAY AS spent_on,
           a.per_day * (1 - 0.2 * d.ago / 365)
             * (0.8 + 0.4 * CONV(LEFT(MD5(CONCAT('a', d.ago, a.platform)), 8), 16, 10) / 4294967296) AS amount,
           a.per_click
    FROM days d
    JOIN businesses b
    JOIN users u ON u.id = b.owner_id AND u.email = 'jonathan@bizznalatics.com'
    CROSS JOIN (SELECT 'facebook' AS platform, 36000 AS per_day, 14 AS per_click
                UNION ALL SELECT 'google', 25500, 22
                UNION ALL SELECT 'tiktok', 25000, 9) a
)
SELECT business_id, platform, spent_on, ROUND(amount, 2), FLOOR(amount / per_click) FROM rolls;

INSERT INTO email_campaigns (business_id, subject, sent_on, sent, delivered, opened, clicked)
WITH RECURSIVE weeks (ago) AS (
    SELECT 0 UNION ALL SELECT ago + 1 FROM weeks WHERE ago < 103
),
rolls AS (
    SELECT b.id AS business_id, w.ago, 11800 - 55 * w.ago AS sent,
           CONV(LEFT(MD5(CONCAT('e', w.ago)), 8), 16, 10) / 4294967296 AS dice
    FROM weeks w
    JOIN businesses b
    JOIN users u ON u.id = b.owner_id AND u.email = 'jonathan@bizznalatics.com'
)
SELECT business_id,
       ELT(1 + ago % 4, 'New in this week', 'Set up your counter in a day', 'Offers for shop owners', 'Customer story'),
       CURDATE() - INTERVAL (ago * 7 + 1) DAY, sent,
       FLOOR(sent * (0.945 + 0.035 * dice)), FLOOR(sent * (0.26 + 0.10 * dice)), FLOOR(sent * (0.028 + 0.02 * dice))
FROM rolls;

INSERT INTO store_reviews (business_id, rating, comment, reviewed_on)
WITH RECURSIVE numbers (n) AS (
    SELECT 0 UNION ALL SELECT n + 1 FROM numbers WHERE n < 239
),
rolls AS (
    SELECT b.id AS business_id, n, CONV(LEFT(MD5(CONCAT('r', n)), 8), 16, 10) / 4294967296 AS dice
    FROM numbers
    JOIN businesses b
    JOIN users u ON u.id = b.owner_id AND u.email = 'jonathan@bizznalatics.com'
),
rated AS (
    SELECT business_id, n,
           CASE WHEN dice < 0.56 THEN 5 WHEN dice < 0.84 THEN 4 WHEN dice < 0.94 THEN 3 WHEN dice < 0.98 THEN 2 ELSE 1 END AS rating
    FROM rolls
)
SELECT business_id, rating,
       ELT(rating, 'Waited a long time and nobody helped.', 'The item I wanted was out of stock.',
           'Good products, but the shop was crowded.', 'Friendly staff and fair prices.',
           'They set everything up for me. Very helpful.'),
       CURDATE() - INTERVAL (n * 3) DAY
FROM rated;

COMMIT;
