-- =====================================================================
--  Bizznalatics - demo data (run AFTER schema.sql in MySQL Workbench 8.0 CE)
--  Every demo account uses the password:  Demo@1234
--    jonathan@bizznalatics.com  (seller, has business data -> full dashboard)
--    sarah@bizznalatics.com     (seller)
--    michael@bizznalatics.com   (buyer)
--    priya@bizznalatics.com     (consultant)
-- =====================================================================

USE business_listing;
SET FOREIGN_KEY_CHECKS = 1;
START TRANSACTION;

-- industries
INSERT INTO categories (id, name, slug, default_multiple) VALUES
    (1, 'Restaurants & Food', 'restaurants-food', 2.8),
    (2, 'Software & SaaS', 'software-saas', 6.5),
    (3, 'Retail & E-commerce', 'retail-ecommerce', 3.2),
    (4, 'Manufacturing', 'manufacturing', 4.5),
    (5, 'Professional Services', 'professional-services', 3.8),
    (6, 'Real Estate', 'real-estate', 5.0),
    (7, 'Hospitality & Rentals', 'hospitality-rentals', 3.5),
    (8, 'Technology Services', 'technology-services', 5.2),
    (9, 'Healthcare', 'healthcare', 5.5),
    (10, 'Construction & Trades', 'construction-trades', 3.4);

-- industry medians used by the dashboard
INSERT INTO industry_benchmarks (category_id, metric_code, label, value, unit, higher_is_better, sort_order) VALUES
    (1, 'gross_margin', 'Gross Margin', 62, 'pct', 1, 1),
    (1, 'ebitda_margin', 'EBITDA Margin', 12, 'pct', 1, 2),
    (1, 'recurring_revenue', 'Recurring Revenue', 10, 'pct', 1, 3),
    (1, 'revenue_growth', 'Revenue Growth (YoY)', 6, 'pct', 1, 4),
    (1, 'customer_concentration', 'Top Customer Share', 5, 'pct', 0, 5),
    (1, 'owner_hours', 'Owner Hours / Week', 45, 'hrs', 0, 6),
    (1, 'cac', 'Customer Acquisition Cost', 4900, 'npr', 0, 7),
    (2, 'gross_margin', 'Gross Margin', 78, 'pct', 1, 1),
    (2, 'ebitda_margin', 'EBITDA Margin', 22, 'pct', 1, 2),
    (2, 'recurring_revenue', 'Recurring Revenue', 75, 'pct', 1, 3),
    (2, 'revenue_growth', 'Revenue Growth (YoY)', 20, 'pct', 1, 4),
    (2, 'customer_concentration', 'Top Customer Share', 15, 'pct', 0, 5),
    (2, 'owner_hours', 'Owner Hours / Week', 40, 'hrs', 0, 6),
    (2, 'cac', 'Customer Acquisition Cost', 168000, 'npr', 0, 7),
    (3, 'gross_margin', 'Gross Margin', 42, 'pct', 1, 1),
    (3, 'ebitda_margin', 'EBITDA Margin', 10, 'pct', 1, 2),
    (3, 'recurring_revenue', 'Recurring Revenue', 15, 'pct', 1, 3),
    (3, 'revenue_growth', 'Revenue Growth (YoY)', 8, 'pct', 1, 4),
    (3, 'customer_concentration', 'Top Customer Share', 8, 'pct', 0, 5),
    (3, 'owner_hours', 'Owner Hours / Week', 45, 'hrs', 0, 6),
    (3, 'cac', 'Customer Acquisition Cost', 6300, 'npr', 0, 7),
    (4, 'gross_margin', 'Gross Margin', 32, 'pct', 1, 1),
    (4, 'ebitda_margin', 'EBITDA Margin', 15, 'pct', 1, 2),
    (4, 'recurring_revenue', 'Recurring Revenue', 35, 'pct', 1, 3),
    (4, 'revenue_growth', 'Revenue Growth (YoY)', 7, 'pct', 1, 4),
    (4, 'customer_concentration', 'Top Customer Share', 20, 'pct', 0, 5),
    (4, 'owner_hours', 'Owner Hours / Week', 45, 'hrs', 0, 6),
    (4, 'cac', 'Customer Acquisition Cost', 350000, 'npr', 0, 7),
    (5, 'gross_margin', 'Gross Margin', 55, 'pct', 1, 1),
    (5, 'ebitda_margin', 'EBITDA Margin', 18, 'pct', 1, 2),
    (5, 'recurring_revenue', 'Recurring Revenue', 45, 'pct', 1, 3),
    (5, 'revenue_growth', 'Revenue Growth (YoY)', 10, 'pct', 1, 4),
    (5, 'customer_concentration', 'Top Customer Share', 15, 'pct', 0, 5),
    (5, 'owner_hours', 'Owner Hours / Week', 40, 'hrs', 0, 6),
    (5, 'cac', 'Customer Acquisition Cost', 126000, 'npr', 0, 7),
    (6, 'gross_margin', 'Gross Margin', 60, 'pct', 1, 1),
    (6, 'ebitda_margin', 'EBITDA Margin', 30, 'pct', 1, 2),
    (6, 'recurring_revenue', 'Recurring Revenue', 70, 'pct', 1, 3),
    (6, 'revenue_growth', 'Revenue Growth (YoY)', 6, 'pct', 1, 4),
    (6, 'customer_concentration', 'Top Customer Share', 10, 'pct', 0, 5),
    (6, 'owner_hours', 'Owner Hours / Week', 35, 'hrs', 0, 6),
    (6, 'cac', 'Customer Acquisition Cost', 210000, 'npr', 0, 7),
    (7, 'gross_margin', 'Gross Margin', 65, 'pct', 1, 1),
    (7, 'ebitda_margin', 'EBITDA Margin', 20, 'pct', 1, 2),
    (7, 'recurring_revenue', 'Recurring Revenue', 20, 'pct', 1, 3),
    (7, 'revenue_growth', 'Revenue Growth (YoY)', 8, 'pct', 1, 4),
    (7, 'customer_concentration', 'Top Customer Share', 10, 'pct', 0, 5),
    (7, 'owner_hours', 'Owner Hours / Week', 45, 'hrs', 0, 6),
    (7, 'cac', 'Customer Acquisition Cost', 8400, 'npr', 0, 7),
    (8, 'gross_margin', 'Gross Margin', 50, 'pct', 1, 1),
    (8, 'ebitda_margin', 'EBITDA Margin', 17, 'pct', 1, 2),
    (8, 'recurring_revenue', 'Recurring Revenue', 55, 'pct', 1, 3),
    (8, 'revenue_growth', 'Revenue Growth (YoY)', 12, 'pct', 1, 4),
    (8, 'customer_concentration', 'Top Customer Share', 18, 'pct', 0, 5),
    (8, 'owner_hours', 'Owner Hours / Week', 40, 'hrs', 0, 6),
    (8, 'cac', 'Customer Acquisition Cost', 210000, 'npr', 0, 7),
    (9, 'gross_margin', 'Gross Margin', 58, 'pct', 1, 1),
    (9, 'ebitda_margin', 'EBITDA Margin', 18, 'pct', 1, 2),
    (9, 'recurring_revenue', 'Recurring Revenue', 40, 'pct', 1, 3),
    (9, 'revenue_growth', 'Revenue Growth (YoY)', 9, 'pct', 1, 4),
    (9, 'customer_concentration', 'Top Customer Share', 12, 'pct', 0, 5),
    (9, 'owner_hours', 'Owner Hours / Week', 40, 'hrs', 0, 6),
    (9, 'cac', 'Customer Acquisition Cost', 35000, 'npr', 0, 7),
    (10, 'gross_margin', 'Gross Margin', 28, 'pct', 1, 1),
    (10, 'ebitda_margin', 'EBITDA Margin', 11, 'pct', 1, 2),
    (10, 'recurring_revenue', 'Recurring Revenue', 15, 'pct', 1, 3),
    (10, 'revenue_growth', 'Revenue Growth (YoY)', 7, 'pct', 1, 4),
    (10, 'customer_concentration', 'Top Customer Share', 20, 'pct', 0, 5),
    (10, 'owner_hours', 'Owner Hours / Week', 50, 'hrs', 0, 6),
    (10, 'cac', 'Customer Acquisition Cost', 252000, 'npr', 0, 7);

-- demo accounts (password hashes for Demo@1234)
INSERT INTO users (id, full_name, email, password_hash, role, phone, company, job_title, bio) VALUES
    (1, 'Jonathan Doe', 'jonathan@bizznalatics.com', 'scrypt:32768:8:1$XhXD3lawycZrS7Od$171b69c2c27f2c0ce1aa36608091c64547daaf780b2d73a12441de28454d7c8e61ab0cb54d0ae3f62e91132f3d39e9dd3d3ff0f7ce9d8f0d3fb8ceb560eab197', 'seller', '+1 512 555 0142', 'Doe Digital Solutions', 'Founder & CEO', 'Building and scaling B2B software since 2016. Preparing for an exit in the next 18 months.'),
    (2, 'Sarah Chen', 'sarah@bizznalatics.com', 'scrypt:32768:8:1$XhXD3lawycZrS7Od$171b69c2c27f2c0ce1aa36608091c64547daaf780b2d73a12441de28454d7c8e61ab0cb54d0ae3f62e91132f3d39e9dd3d3ff0f7ce9d8f0d3fb8ceb560eab197', 'seller', '+1 415 555 0188', 'Chen Ventures', 'Managing Partner', 'Serial operator with a portfolio of hospitality and software businesses.'),
    (3, 'Michael Ross', 'michael@bizznalatics.com', 'scrypt:32768:8:1$XhXD3lawycZrS7Od$171b69c2c27f2c0ce1aa36608091c64547daaf780b2d73a12441de28454d7c8e61ab0cb54d0ae3f62e91132f3d39e9dd3d3ff0f7ce9d8f0d3fb8ceb560eab197', 'buyer', '+1 646 555 0110', 'Ross Capital Partners', 'Principal', 'Looking for profitable businesses between $1M and $10M EV.'),
    (4, 'Priya Sharma', 'priya@bizznalatics.com', 'scrypt:32768:8:1$XhXD3lawycZrS7Od$171b69c2c27f2c0ce1aa36608091c64547daaf780b2d73a12441de28454d7c8e61ab0cb54d0ae3f62e91132f3d39e9dd3d3ff0f7ce9d8f0d3fb8ceb560eab197', 'consultant', '+1 312 555 0167', 'Sharma M&A Advisory', 'M&A Advisor', 'Sell-side advisor for owner-operated businesses.');

-- businesses for sale (ebitda_margin is filled in by MySQL automatically)
INSERT INTO listings (id, seller_id, category_id, title, location, summary, description, asking_price, annual_revenue, ebitda, employees, year_established, status, views) VALUES
    (1, 2, 1, 'Riverside Bistro', 'Portland, OR', 'Waterfront farm-to-table bistro with 120 covers, full liquor licence and strong weekend brunch trade.', 'Operating for 11 years in the Pearl District with a loyal local following. Lease runs to 2032 with two 5-year options. Management team in place; owner works 20 hours per week. Catering and private events contribute 18% of revenue.', 161000000, 294000000, 54600000, 34, 2014, 'active', 412),
    (2, 2, 2, 'CloudLedger', 'San Francisco, CA', 'Bookkeeping SaaS for small agencies. 1,900 paying accounts, 92% gross margin and 4% monthly churn.', 'Product-led growth with almost no paid acquisition. Stack: Python, PostgreSQL, AWS. Founder handles product; a contractor team of 6 handles engineering and support. All revenue is monthly or annual subscriptions.', 686000000, 207200000, 85400000, 9, 2018, 'active', 688),
    (3, 2, 3, 'Trailhead Outfitters', 'Denver, CO', 'Outdoor gear retailer with one flagship store and a fast-growing Shopify store (45% of sales).', 'Strong brand in the Front Range climbing community. Inventory included at cost. Email list of 38,000 subscribers. Seller will provide 3 months of transition support.', 203000000, 504000000, 57400000, 22, 2009, 'active', 301),
    (4, 4, 4, 'Precision Mold Works', 'Cleveland, OH', 'ISO 9001 plastic injection mould maker serving automotive and medical device customers.', '14 CNC and EDM machines, 32,000 sq ft owned facility (available separately). Top customer is 18% of revenue. Skilled second-line management. Backlog of 7 months.', 868000000, 1372000000, 193200000, 58, 1987, 'active', 245),
    (5, 4, 5, 'Sterling Advisory Group', 'Chicago, IL', 'Boutique tax and advisory firm with 400 recurring business clients and 60% retainer revenue.', 'Partners are staying 2 years post-close. Low client concentration; no client above 4% of fees. Cloud-based practice management.', 385000000, 434000000, 100800000, 19, 2004, 'active', 197),
    (6, 2, 7, 'Lakeside Rental Fleet', 'Lake Tahoe, CA', '42 boats and 60 kayaks/paddleboards across two marinas, plus online booking platform.', 'Seasonal business (May-October) with 68% repeat bookings. Marina slip agreements transfer to buyer. Equipment average age 4 years.', 264600000, 231000000, 75600000, 16, 2012, 'active', 356),
    (7, 1, 8, 'Summit Hosting Co', 'Salt Lake City, UT', 'Managed WordPress hosting for 1,200 agencies and small businesses, 85% recurring.', 'Hosted on two colocated data centres plus AWS failover. Support is outsourced to a 24/7 team. Low churn (1.6% monthly).', 462000000, 240800000, 82600000, 11, 2013, 'active', 274),
    (8, 3, 6, 'Northview Realty Group', 'Seattle, WA', 'Residential property management company managing 640 doors with long-term contracts.', 'Management contracts average 6 years tenure. Includes brokerage licence and 8 agents. Owner works 25 hours per week.', 574000000, 343000000, 114800000, 24, 2006, 'under_offer', 522),
    (9, 4, 9, 'Harbor Dental Studio', 'San Diego, CA', 'Two-chair cosmetic and general dentistry practice with 2,800 active patients.', 'Modern digital equipment (CEREC, intraoral scanners). Associate dentist willing to stay. Lease runs to 2030.', 231000000, 266000000, 64400000, 12, 2011, 'active', 188),
    (10, 2, 10, 'Apex Roofing & Restoration', 'Dallas, TX', 'Residential roofing and storm restoration contractor with 4 crews and insurance carrier relationships.', 'Average job size Rs 20,72,000. Strong Google reviews (4.8, 600+ reviews). Fleet of 9 trucks included.', 329000000, 756000000, 96600000, 41, 2010, 'active', 167),
    (11, 3, 3, 'Bloom & Basket Florals', 'Nashville, TN', 'Florist and gift shop with wedding and corporate subscription business.', 'Corporate weekly arrangements give 30% recurring revenue. Fully trained staff. Includes delivery van.', 58800000, 109200000, 20300000, 8, 2015, 'active', 143),
    (12, 3, 1, 'Golden Crust Bakery', 'Boston, MA', 'Artisan bakery with wholesale accounts to 35 cafes and a busy retail counter.', 'Wholesale is 55% of revenue with standing orders. Commercial kitchen recently refitted. Head baker of 8 years stays on.', 123200000, 189000000, 32900000, 15, 2013, 'active', 209),
    (13, 1, 2, 'Meridian Route Planner', 'Austin, TX', 'Route optimisation SaaS for regional delivery fleets, 140 B2B customers on annual contracts.', 'Net revenue retention 118%. Built on Go and React. Founder looking to focus on core business.', 364000000, 114800000, 42000000, 6, 2019, 'draft', 0);

-- saved listings
INSERT INTO watchlist (id, user_id, listing_id) VALUES
    (1, 3, 2),
    (2, 3, 4),
    (3, 3, 7),
    (4, 1, 2),
    (5, 1, 5),
    (6, 4, 8);

-- buyer messages
INSERT INTO inquiries (id, listing_id, sender_id, message, status) VALUES
    (1, 1, 3, 'Hi Sarah, we are interested in Riverside Bistro. Could you share the last 3 years of P&L and the lease terms?', 'new'),
    (2, 2, 3, 'Hello, CloudLedger looks like a great fit for our fund. What does churn look like by cohort?', 'read'),
    (3, 7, 4, 'Hi Jonathan, I represent a strategic buyer in the hosting space. Would you be open to a call this week?', 'new'),
    (4, 4, 3, 'Is the Precision Mold Works facility available for a sale-leaseback?', 'new');

-- Jonathan's own company (feeds the valuation dashboard)
INSERT INTO businesses (id, owner_id, name, category_id, location, founded_year) VALUES
    (1, 1, 'Doe Digital Solutions', 2, 'Austin, TX', 2016);

INSERT INTO financials (business_id, fiscal_year, revenue, ebitda, gross_profit, recurring_revenue_pct, top_customer_pct, owner_hours_per_week, marketing_spend, new_customers) VALUES
    (1, 2021, 226800000, 33600000, 168000000, 41, 30, 60, 25200000, 120),
    (1, 2022, 277200000, 43400000, 207200000, 44, 27, 58, 29400000, 140),
    (1, 2023, 337400000, 58800000, 254800000, 46, 25, 55, 35000000, 150),
    (1, 2024, 390600000, 78400000, 296800000, 48, 23, 52, 40600000, 160),
    (1, 2025, 478800000, 101500000, 364000000, 50, 21, 50, 47600000, 170);

INSERT INTO revenue_streams (business_id, label, amount) VALUES
    (1, 'Subscriptions', 239400000),
    (1, 'Implementation', 114800000),
    (1, 'Consulting', 75600000),
    (1, 'Support Plans', 49000000);

INSERT INTO activity_log (user_id, action, detail) VALUES
    (1, 'register', NULL),
    (2, 'register', NULL),
    (3, 'register', NULL),
    (4, 'register', NULL),
    (2, 'listing_create', 'Riverside Bistro'),
    (1, 'listing_create', 'Summit Hosting Co'),
    (1, 'business_update', 'financials 2025');

COMMIT;

-- Check it worked:
-- SELECT id, title, asking_price, ebitda_margin, status FROM listings;
-- SELECT * FROM v_listing_cards WHERE status = 'active' ORDER BY views DESC;
-- SELECT fiscal_year, revenue,
--        LAG(revenue) OVER (ORDER BY fiscal_year) AS last_year,
--        ROUND((revenue - LAG(revenue) OVER (ORDER BY fiscal_year))
--              / LAG(revenue) OVER (ORDER BY fiscal_year) * 100, 1) AS growth_pct
-- FROM financials WHERE business_id = 1;
