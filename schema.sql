CREATE TABLE IF NOT EXISTS activities (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    activity_date date NOT NULL,
    kind          text NOT NULL,
    distance_km   numeric(6, 2) NOT NULL DEFAULT 0 CHECK (distance_km >= 0),
    minutes       integer NOT NULL DEFAULT 0 CHECK (minutes >= 0),
    note          text NOT NULL DEFAULT '',
    created_at    timestamptz NOT NULL DEFAULT now(),
    CHECK (distance_km > 0 OR minutes > 0)
);
CREATE INDEX IF NOT EXISTS activities_date_idx ON activities (activity_date);

CREATE TABLE IF NOT EXISTS login_failures (
    ip        text NOT NULL,
    failed_at timestamptz NOT NULL DEFAULT now()
);
