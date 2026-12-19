-- Safe to run more than once.

CREATE TABLE IF NOT EXISTS transactions (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source       text NOT NULL CHECK (source IN ('email', 'teller')),
    source_id    text NOT NULL,
    bank         text NOT NULL,
    card_last4   text CHECK (card_last4 ~ '^[0-9]{4}$'),
    merchant     text NOT NULL,
    amount_cents bigint NOT NULL CHECK (amount_cents > 0),
    currency     text NOT NULL DEFAULT 'USD',
    kind         text NOT NULL DEFAULT 'purchase' CHECK (kind IN ('purchase', 'refund')),
    txn_datetime timestamptz NOT NULL,
    status       text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'posted')),
    category     text,
    raw_subject  text,
    created_at   timestamptz NOT NULL DEFAULT now(),
    notified_at  timestamptz,
    UNIQUE (source, source_id)
);

CREATE INDEX IF NOT EXISTS transactions_txn_datetime_idx ON transactions (txn_datetime);

CREATE TABLE IF NOT EXISTS processed_emails (
    message_id   text PRIMARY KEY,
    processed_at timestamptz NOT NULL DEFAULT now(),
    parse_ok     boolean NOT NULL,
    error        text
);
