-- Add missing Stripe columns to users_user table
-- This script should be run in the PostgreSQL database

-- Add stripe_customer_id column
ALTER TABLE users_user ADD COLUMN IF NOT EXISTS stripe_customer_id VARCHAR(100);

-- Add subscription_status column
ALTER TABLE users_user ADD COLUMN IF NOT EXISTS subscription_status VARCHAR(20) DEFAULT 'free' NOT NULL;

-- Add subscription_expires column
ALTER TABLE users_user ADD COLUMN IF NOT EXISTS subscription_expires TIMESTAMP;

-- Add trial_start column
ALTER TABLE users_user ADD COLUMN IF NOT EXISTS trial_start TIMESTAMP;

-- Add trial_end column
ALTER TABLE users_user ADD COLUMN IF NOT EXISTS trial_end TIMESTAMP;

-- Add referral_code column
ALTER TABLE users_user ADD COLUMN IF NOT EXISTS referral_code VARCHAR(20) UNIQUE;

-- Add referred_by_id column
ALTER TABLE users_user ADD COLUMN IF NOT EXISTS referred_by_id INTEGER;

-- Add bonus_pages column
ALTER TABLE users_user ADD COLUMN IF NOT EXISTS bonus_pages INTEGER DEFAULT 0 NOT NULL;

-- Add foreign key constraint for referred_by_id
DO $$ 
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints 
        WHERE constraint_name = 'users_user_referred_by_id_fkey'
    ) THEN
        ALTER TABLE users_user 
        ADD CONSTRAINT users_user_referred_by_id_fkey 
        FOREIGN KEY (referred_by_id) REFERENCES users_user(id);
    END IF;
END $$;

-- Verify the schema
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns 
WHERE table_name = 'users_user'
AND column_name IN (
    'stripe_customer_id', 'subscription_status', 'subscription_expires',
    'trial_start', 'trial_end', 'referral_code', 'referred_by_id', 'bonus_pages'
)
ORDER BY column_name;
