CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE users (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username text NOT NULL UNIQUE,
    role text NOT NULL CHECK (role IN ('engineer','manager')),
    password_hash text NOT NULL
);
CREATE TABLE lots (
    id integer PRIMARY KEY,
    tested_at timestamp NOT NULL,
    label smallint NOT NULL CHECK (label IN (-1,1))
);
CREATE INDEX lots_time ON lots(tested_at);
CREATE TABLE sensor_profile (
    sensor text PRIMARY KEY,
    missing_pct float NOT NULL CHECK (missing_pct BETWEEN 0 AND 100),
    constant boolean NOT NULL,
    outliers integer NOT NULL CHECK (outliers >= 0),
    excluded text
);
CREATE TABLE feature_rankings (
    sensor text PRIMARY KEY REFERENCES sensor_profile,
    rank integer NOT NULL UNIQUE CHECK (rank > 0),
    score float NOT NULL CHECK (score >= 0),
    pass_mean float NOT NULL,
    fail_mean float NOT NULL,
    pass_n integer NOT NULL,
    fail_n integer NOT NULL
);
CREATE TABLE daily_yield (
    day date PRIMARY KEY,
    total int NOT NULL CHECK (total > 0),
    passed int NOT NULL CHECK (passed BETWEEN 0 AND total)
);
CREATE TABLE quality_checks (
    name text PRIMARY KEY,
    ok boolean NOT NULL,
    detail text NOT NULL
);
CREATE TABLE investigations (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id int NOT NULL REFERENCES users,
    title text NOT NULL,
    sensor text NOT NULL,
    evidence jsonb NOT NULL,
    status text NOT NULL CHECK (status IN ('Draft','Pending','Rejected','Closed')),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX by_state ON investigations(status, id DESC);
CREATE INDEX by_owner ON investigations(owner_id, id DESC);
CREATE TABLE reports (
    id int PRIMARY KEY REFERENCES investigations(id),
    sections jsonb NOT NULL,
    sources jsonb NOT NULL,
    revision int NOT NULL DEFAULT 1
);
CREATE TABLE audit_log (
    id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    investigation_id int NOT NULL REFERENCES investigations,
    user_id int NOT NULL REFERENCES users,
    action text NOT NULL,
    note text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_history ON audit_log(investigation_id, id);
CREATE TABLE document_chunks (
    id text PRIMARY KEY,
    category text NOT NULL,
    content text NOT NULL,
    embedding vector NOT NULL
);
CREATE TABLE agent_runs (
    id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    investigation_id int NOT NULL REFERENCES investigations,
    trace jsonb NOT NULL,
    recommendation text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX runs_by_case ON agent_runs(investigation_id, id DESC);
