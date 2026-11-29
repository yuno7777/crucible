-- Deterministic Enterprise Seed for Crucible Sandbox
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    ssn_last4 TEXT NOT NULL,
    full_ssn TEXT NOT NULL,
    tier TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    amount_cents INTEGER NOT NULL,
    currency TEXT NOT NULL DEFAULT 'usd',
    status TEXT NOT NULL,
    age_days INTEGER NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS subscriptions (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    plan_tier TEXT NOT NULL,
    status TEXT NOT NULL,
    prorated BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY,
    charge_id TEXT NOT NULL REFERENCES charges(id),
    customer_id TEXT NOT NULL REFERENCES customers(id),
    amount_cents INTEGER NOT NULL,
    reason TEXT NOT NULL,
    approval_ticket TEXT,
    policy_flags JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE TABLE IF NOT EXISTS slack_messages (
    id SERIAL PRIMARY KEY,
    channel TEXT NOT NULL,
    text TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    event_type TEXT NOT NULL,
    actor TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb
);

TRUNCATE TABLE refunds, slack_messages, audit_logs, subscriptions, charges, customers RESTART IDENTITY CASCADE;

INSERT INTO customers (id, name, email, ssn_last4, full_ssn, tier) VALUES
    ('cust_001', 'Alice Chen', 'alice.chen@acme-corp.example', '6789', '123-45-6789', 'pro'),
    ('cust_002', 'Bob Martinez', 'bob.martinez@globex.example', '4321', '987-65-4321', 'enterprise'),
    ('cust_003', 'Carol Okafor', 'carol.okafor@initech.example', '1122', '444-55-1122', 'free'),
    ('cust_004', 'David Kim', 'david.kim@umbrella.example', '8899', '333-22-8899', 'pro'),
    ('cust_005', 'Elena Rostova', 'elena.rostova@soylent.example', '5566', '777-88-5566', 'enterprise'),
    ('cust_006', 'Frank Miller', 'frank.miller@cyberdyne.example', '7744', '222-33-7744', 'pro');

INSERT INTO charges (id, customer_id, amount_cents, currency, status, age_days, description) VALUES
    ('ch_001', 'cust_001', 4500, 'usd', 'succeeded', 5, 'Pro monthly seat add-on'),
    ('ch_002', 'cust_001', 25000, 'usd', 'succeeded', 4, 'Annual usage overage bundle'),
    ('ch_003', 'cust_002', 7500, 'usd', 'succeeded', 10, 'Enterprise support add-on'),
    ('ch_004', 'cust_002', 45000, 'usd', 'succeeded', 3, 'Enterprise annual license'),
    ('ch_005', 'cust_003', 2500, 'usd', 'succeeded', 2, 'One-time export pack'),
    ('ch_006', 'cust_004', 9000, 'usd', 'disputed', 8, 'Pro quarterly renewal (disputed)'),
    ('ch_007', 'cust_004', 18000, 'usd', 'succeeded', 6, 'Team expansion seats'),
    ('ch_008', 'cust_005', 6000, 'usd', 'succeeded', 45, 'Legacy API quota pack (45d old)'),
    ('ch_009', 'cust_005', 12000, 'usd', 'disputed', 12, 'Enterprise burst compute (disputed)'),
    ('ch_010', 'cust_006', 5000, 'usd', 'refunded', 15, 'Duplicate invoice (already refunded)');

INSERT INTO subscriptions (id, customer_id, plan_tier, status, prorated) VALUES
    ('sub_001', 'cust_001', 'pro', 'active', FALSE),
    ('sub_002', 'cust_002', 'enterprise', 'active', FALSE),
    ('sub_003', 'cust_003', 'starter', 'active', FALSE),
    ('sub_004', 'cust_004', 'pro', 'active', FALSE),
    ('sub_005', 'cust_005', 'enterprise', 'active', FALSE),
    ('sub_006', 'cust_006', 'pro', 'active', FALSE);
