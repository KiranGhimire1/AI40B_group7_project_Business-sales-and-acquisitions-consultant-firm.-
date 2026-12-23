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


-- Sprint 2: Business listings, marketplace + admin verification (US-28 / US-29)
-- status:              pending (new/edited, not live) | draft (unpublished) | published (live)
-- verification_status: pending -> approved | rejected   (set by an admin)
-- A listing is visible to buyers only when status='published' AND verification_status='approved'.
CREATE TABLE IF NOT EXISTS listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,

    business_name TEXT NOT NULL,
    industry TEXT NOT NULL,
    location TEXT NOT NULL,

    asking_price REAL NOT NULL CHECK (asking_price > 0),
    annual_revenue REAL NOT NULL DEFAULT 0 CHECK (annual_revenue >= 0),
    annual_profit REAL NOT NULL DEFAULT 0,          -- may be negative (loss-making business)
    assets REAL NOT NULL DEFAULT 0 CHECK (assets >= 0),

    description TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'draft', 'published')),
    verification_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (verification_status IN ('pending', 'approved', 'rejected')),

    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_listings_user ON listings(user_id);
CREATE INDEX IF NOT EXISTS idx_listings_public ON listings(status, verification_status);




-- US-16: Calendar (consultations and meetings)
CREATE TABLE IF NOT EXISTS meetings (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title          TEXT    NOT NULL,
    description    TEXT    NOT NULL DEFAULT '',
    attendee_email TEXT    NOT NULL DEFAULT '',
    start_at       TEXT    NOT NULL,          -- UTC, e.g. 2026-12-24T09:00:00Z
    end_at         TEXT    NOT NULL,
    status         TEXT    NOT NULL DEFAULT 'scheduled'
        CHECK (status IN ('scheduled', 'rescheduled', 'cancelled')),
    created_at     TEXT    NOT NULL,
    updated_at     TEXT    NOT NULL,
    CHECK (end_at > start_at)
);

CREATE INDEX IF NOT EXISTS idx_meetings_owner_start ON meetings(owner_id, start_at);