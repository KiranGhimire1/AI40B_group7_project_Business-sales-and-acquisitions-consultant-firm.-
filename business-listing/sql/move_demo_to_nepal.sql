-- Moves the demo businesses in an older database to Nepal. New databases get this from seed.sql.
-- Every line only changes a row that still has the original demo text, so your own changes are kept.

USE business_listing;

UPDATE listings SET description = REPLACE(description, 'the Pearl District', 'Lakeside'), location = 'Pokhara' WHERE id = 1 AND title = 'Riverside Bistro' AND location = 'Portland, OR';
UPDATE listings SET location = 'Lalitpur' WHERE id = 2 AND title = 'CloudLedger' AND location = 'San Francisco, CA';
UPDATE listings SET description = REPLACE(description, 'the Front Range climbing community', 'the trekking and climbing community'), location = 'Thamel, Kathmandu' WHERE id = 3 AND title = 'Trailhead Outfitters' AND location = 'Denver, CO';
UPDATE listings SET location = 'Biratnagar' WHERE id = 4 AND title = 'Precision Mold Works' AND location = 'Cleveland, OH';
UPDATE listings SET location = 'Kathmandu' WHERE id = 5 AND title = 'Sterling Advisory Group' AND location = 'Chicago, IL';
UPDATE listings SET summary = REPLACE(summary, 'two marinas', 'two jetties'), description = REPLACE(REPLACE(description, '(May-October)', '(September-May)'), 'Marina slip agreements', 'Jetty agreements'), location = 'Pokhara' WHERE id = 6 AND title = 'Lakeside Rental Fleet' AND location = 'Lake Tahoe, CA';
UPDATE listings SET location = 'Lalitpur' WHERE id = 7 AND title = 'Summit Hosting Co' AND location = 'Salt Lake City, UT';
UPDATE listings SET summary = REPLACE(summary, '640 doors', '640 homes'), location = 'Kathmandu' WHERE id = 8 AND title = 'Northview Realty Group' AND location = 'Seattle, WA';
UPDATE listings SET location = 'Bharatpur' WHERE id = 9 AND title = 'Harbor Dental Studio' AND location = 'San Diego, CA';
UPDATE listings SET summary = REPLACE(summary, 'insurance carrier relationships', 'insurance company contracts'), location = 'Butwal' WHERE id = 10 AND title = 'Apex Roofing & Restoration' AND location = 'Dallas, TX';
UPDATE listings SET location = 'Lalitpur' WHERE id = 11 AND title = 'Bloom & Basket Florals' AND location = 'Nashville, TN';
UPDATE listings SET location = 'Bhaktapur' WHERE id = 12 AND title = 'Golden Crust Bakery' AND location = 'Boston, MA';
UPDATE listings SET location = 'Kathmandu' WHERE id = 13 AND title = 'Meridian Route Planner' AND location = 'Austin, TX';
UPDATE users SET phone = '+977 1 000 0142' WHERE id = 1 AND phone = '+1 512 555 0142';
UPDATE users SET phone = '+977 1 000 0188' WHERE id = 2 AND phone = '+1 415 555 0188';
UPDATE users SET phone = '+977 1 000 0110' WHERE id = 3 AND phone = '+1 646 555 0110';
UPDATE users SET phone = '+977 1 000 0167' WHERE id = 4 AND phone = '+1 312 555 0167';
UPDATE users SET bio = 'Looking for profitable businesses worth Rs 14 crore to Rs 140 crore.' WHERE id = 3 AND bio = 'Looking for profitable businesses between $1M and $10M EV.';
UPDATE businesses SET location = 'Kathmandu' WHERE id = 1 AND name = 'Doe Digital Solutions' AND location = 'Austin, TX';
