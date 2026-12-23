-- Bizz Analytics: tables needed for US-03 (Profile) and US-30 (Logout).
-- `users` follows the ERD (User_ID, Name, Email, Password_Hash, Role) plus profile fields.

CREATE TABLE IF NOT EXISTS users (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    name                  TEXT    NOT NULL,
    email                 TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash         TEXT    NOT NULL,
    role                  TEXT    NOT NULL CHECK (role IN ('seller','buyer','consultant','admin')),
    email_verified        INTEGER NOT NULL DEFAULT 0,

    -- profile details (US-03)
    company               TEXT    DEFAULT '',
    phone                 TEXT    DEFAULT '',
    location              TEXT    DEFAULT '',
    industry              TEXT    DEFAULT '',
    specialization        TEXT    NOT NULL DEFAULT '',
    experience_years      INTEGER NOT NULL DEFAULT 0 CHECK (experience_years >= 0),
    availability          TEXT    NOT NULL DEFAULT 'Available'
    CHECK (availability IN ('Available', 'Busy',
    'Unavailable')),
    bio                   TEXT    DEFAULT '',
    avatar                TEXT    DEFAULT '',

    -- email change waiting for verification
    pending_email         TEXT,
    pending_email_token   TEXT,
    pending_email_expires TEXT,

    -- account preferences (Settings screen)
    notify_offers         INTEGER NOT NULL DEFAULT 1,
    notify_deals          INTEGER NOT NULL DEFAULT 1,
    notify_marketing      INTEGER NOT NULL DEFAULT 0,

    created_at            TEXT    NOT NULL,
    updated_at            TEXT    NOT NULL
);

-- Server-side sessions. Only a SHA-256 hash of the token is stored.
-- Deleting the row = the token is invalidated (US-30).
CREATE TABLE IF NOT EXISTS sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    token_hash  TEXT    NOT NULL UNIQUE,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    csrf_token  TEXT    NOT NULL,
    created_at  TEXT    NOT NULL,
    expires_at  TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);

-- US-08: Buyer Watchlist
CREATE TABLE IF NOT EXISTS watchlist_deals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    business_name TEXT NOT NULL,
    category TEXT DEFAULT '',
    estimated_value REAL NOT NULL DEFAULT 0,
    stage TEXT NOT NULL DEFAULT 'Interested'
        CHECK (stage IN (
            'Interested',
            'Negotiation',
            'Due Diligence',
            'Agreement',
            'Completed',
            'Cancelled'
        )),
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_watchlist_user
ON watchlist_deals(user_id);


-- Sprint 2: Business Valuation
CREATE TABLE IF NOT EXISTS business_valuations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,

    business_name TEXT NOT NULL,
     industry TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'NPR',

    annual_revenue REAL NOT NULL DEFAULT 0
        CHECK (annual_revenue >= 0),

    annual_profit REAL NOT NULL DEFAULT 0,

    total_assets REAL NOT NULL DEFAULT 0
        CHECK (total_assets >= 0),

    total_liabilities REAL NOT NULL DEFAULT 0
        CHECK (total_liabilities >= 0),

    revenue_multiple REAL,
    revenue_value REAL,

    profit_multiple REAL,
    profit_value REAL,

    asset_value REAL NOT NULL,
    estimated_value REAL,

    valuation_method TEXT NOT NULL DEFAULT 'asset_based'
        CHECK (valuation_method IN (
            'asset_based',
            'profit_based',
            'revenue_based'
        )),

    assumptions TEXT DEFAULT '',

    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_valuations_user
ON business_valuations(user_id);

-- Sprint 3: US-05 Customer Support and US-06 Contact Us
CREATE TABLE IF NOT EXISTS support_tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subject TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'General',
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open'
        CHECK (status IN ('Open', 'In Progress', 'Resolved', 'Closed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_support_tickets_user
ON support_tickets(user_id);


-- Sprint 4: Consultant Reviews
CREATE TABLE IF NOT EXISTS consultant_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    consultant_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,

    buyer_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,

    rating INTEGER NOT NULL
        CHECK (rating BETWEEN 1 AND 5),

    comment TEXT NOT NULL
        CHECK (LENGTH(TRIM(comment)) > 0),

    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,

    UNIQUE (consultant_id, buyer_id)
);

CREATE INDEX IF NOT EXISTS idx_consultant_reviews_consultant
ON consultant_reviews(consultant_id);

CREATE INDEX IF NOT EXISTS idx_consultant_reviews_buyer
ON consultant_reviews(buyer_id);


-- Sprint 4: Review Reporting and Moderation
CREATE TABLE IF NOT EXISTS review_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    review_id INTEGER NOT NULL
        REFERENCES consultant_reviews(id) ON DELETE CASCADE,
    reporter_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,
    reason TEXT NOT NULL
        CHECK (reason IN (
            'Inappropriate content',
            'Fake or misleading review',
            'Harassment or abusive language',
            'Spam',
            'Other'
        )),
    description TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Dismissed', 'Action Taken')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (review_id, reporter_id)
);

CREATE INDEX IF NOT EXISTS idx_review_reports_status
ON review_reports(status);

CREATE INDEX IF NOT EXISTS idx_review_reports_review
ON review_reports(review_id);

-- Sprint 4: US-11 My Deals
-- Genuine buyer-seller transaction records.

CREATE TABLE IF NOT EXISTS deals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE RESTRICT,
    seller_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE RESTRICT,
    consultant_id INTEGER
        REFERENCES users(id) ON DELETE SET NULL,
    business_name TEXT NOT NULL
        CHECK (LENGTH(TRIM(business_name)) > 0),
    proposed_value REAL NOT NULL
        CHECK (proposed_value >= 0),
    currency TEXT NOT NULL DEFAULT 'NPR',
    status TEXT NOT NULL DEFAULT 'Proposed'
        CHECK (status IN (
            'Proposed',
            'Negotiation',
            'Due Diligence',
            'Agreement',
            'Completed',
            'Declined',
            'Cancelled'
        )),
    buyer_confirmed INTEGER NOT NULL DEFAULT 0
        CHECK (buyer_confirmed IN (0, 1)),
    seller_confirmed INTEGER NOT NULL DEFAULT 0
        CHECK (seller_confirmed IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    CHECK (buyer_id != seller_id)
);

CREATE INDEX IF NOT EXISTS idx_deals_buyer ON deals(buyer_id);
CREATE INDEX IF NOT EXISTS idx_deals_seller ON deals(seller_id);
CREATE INDEX IF NOT EXISTS idx_deals_consultant ON deals(consultant_id);
CREATE INDEX IF NOT EXISTS idx_deals_status ON deals(status);

-- Sprint 5: US-19 Analytics and marketplace activity

CREATE TABLE IF NOT EXISTS listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    consultant_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    business_name TEXT NOT NULL,
    industry TEXT NOT NULL,
    location TEXT NOT NULL,
    asking_price REAL NOT NULL CHECK (asking_price > 0),
    annual_revenue REAL NOT NULL DEFAULT 0 CHECK (annual_revenue >= 0),
    annual_profit REAL NOT NULL DEFAULT 0,
    assets REAL NOT NULL DEFAULT 0 CHECK (assets >= 0),
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'draft', 'published')),
    verification_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (verification_status IN ('pending', 'approved', 'rejected')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_listings_user
ON listings(user_id);

CREATE INDEX IF NOT EXISTS idx_listings_consultant
ON listings(consultant_id);

CREATE INDEX IF NOT EXISTS idx_listings_public
ON listings(status, verification_status);

-- Record individual listing page views.
CREATE TABLE IF NOT EXISTS listing_views (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL
        REFERENCES listings(id) ON DELETE CASCADE,
    viewer_id INTEGER
        REFERENCES users(id) ON DELETE SET NULL,
    viewed_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_listing_views_listing_date
ON listing_views(listing_id, viewed_at);

CREATE INDEX IF NOT EXISTS idx_listing_views_viewer_date
ON listing_views(viewer_id, viewed_at);

-- Record genuine inquiries submitted by buyers.
CREATE TABLE IF NOT EXISTS listing_inquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL
        REFERENCES listings(id) ON DELETE CASCADE,
    buyer_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,
    message TEXT NOT NULL
        CHECK (LENGTH(TRIM(message)) > 0),
    status TEXT NOT NULL DEFAULT 'New'
        CHECK (status IN ('New', 'Contacted', 'Converted', 'Closed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_listing_inquiries_listing_date
ON listing_inquiries(listing_id, created_at);

CREATE INDEX IF NOT EXISTS idx_listing_inquiries_buyer_date
ON listing_inquiries(buyer_id, created_at);
